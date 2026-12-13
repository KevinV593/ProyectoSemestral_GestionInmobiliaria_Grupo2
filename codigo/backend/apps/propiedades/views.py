from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils import timezone
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from apps.contratos.forms import ContratoEnAltaForm
from apps.contratos.services import registrar_contrato, url_inventario_amoblado
from apps.usuarios.models import Usuario
from .forms import EditarPropiedadForm, EstadoPropiedadForm, NuevaPropiedadForm, TitularidadForm
from .models import Propiedad, Titularidad
from .portal import OperacionPortafolioView, OperacionView
from .services import cambiar_estado, propiedades_visibles, registrar_titularidad


class PropiedadesView(LoginRequiredMixin, ListView):
    template_name = "propiedades/listado.html"
    context_object_name = "propiedades"

    def get_queryset(self):
        propiedades = propiedades_visibles(self.request.user)
        self.estado = self.request.GET.get("estado")
        if self.estado in Propiedad.Estado.values:
            return propiedades.filter(estado=self.estado)
        self.estado = ""
        return propiedades

    def get_context_data(self, **kwargs):
        return super().get_context_data(
            estados=Propiedad.Estado.choices, estado_actual=self.estado, **kwargs
        )


class DetallePropiedadView(LoginRequiredMixin, DetailView):
    template_name = "propiedades/detalle.html"
    context_object_name = "propiedad"

    def get_queryset(self):
        return propiedades_visibles(self.request.user)

    def get_context_data(self, **kwargs):
        from apps.contratos.models import Contrato

        pestana = self.request.GET.get("pestana")
        hoy = timezone.localdate()
        contrato = Contrato.objects.filter(propiedad=self.object, inicio__lte=hoy).filter(
            Q(fin__isnull=True) | Q(fin__gte=hoy)
        ).order_by("-inicio", "-pk").first()
        return super().get_context_data(
            pestana=pestana if pestana in {"modalidad", "historial"} else "general",
            contrato_vigente=contrato, **kwargs,
        )


class GestionPropiedadMixin(LoginRequiredMixin, PermissionRequiredMixin):
    model = Propiedad
    template_name = "propiedades/formulario.html"

    def has_permission(self):
        return (
            self.request.user.rol in (Usuario.Rol.ADMINISTRADOR, Usuario.Rol.PROPIETARIO)
            and super().has_permission()
        )

    def get_success_url(self):
        return reverse("propiedades:detalle", args=[self.object.pk])


class NuevaPropiedadView(GestionPropiedadMixin, CreateView):
    form_class = NuevaPropiedadForm
    permission_required = "propiedades.add_propiedad"
    template_name = "propiedades/alta.html"
    extra_context = {"titulo_formulario": "Nueva propiedad"}

    def has_permission(self):
        return self.request.user.rol == Usuario.Rol.PROPIETARIO or super().has_permission()

    def permite_contrato(self):
        return (
            self.request.user.rol == Usuario.Rol.PROPIETARIO
            or self.request.user.has_perm("contratos.add_contrato")
        )

    def get_context_data(self, **kwargs):
        if self.permite_contrato() and "contrato_form" not in kwargs:
            kwargs["contrato_form"] = self.formulario_contrato()
        return super().get_context_data(**kwargs)

    def formulario_contrato(self, *args, **kwargs):
        return ContratoEnAltaForm(
            *args, prefix="contrato", use_required_attribute=False,
            inmuebles=propiedades_visibles(self.request.user), **kwargs,
        )

    def form_valid(self, form):
        contrato = None
        nuevo_contrato = None
        if self.request.POST.get("adjuntar_contrato") == "on":
            if not self.permite_contrato():
                raise PermissionDenied
            contrato = self.formulario_contrato(
                self.request.POST, self.request.FILES,
                estado_propiedad=form.cleaned_data["estado"],
            )
            if not contrato.is_valid():
                return self.render_to_response(self.get_context_data(
                    form=form, contrato_form=contrato, adjuntar_contrato=True,
                ))

        try:
            with transaction.atomic():
                self.object = form.save()
                if self.request.user.rol == Usuario.Rol.PROPIETARIO:
                    Titularidad.objects.create(
                        propiedad=self.object, propietario=self.request.user, fecha_inicio=timezone.localdate()
                    )
                if contrato is not None:
                    nuevo_contrato = registrar_contrato(propiedad=self.object, **contrato.cleaned_data)
        except ValidationError as error:
            self.object = None
            if contrato is None:
                raise
            contrato.add_error(None, error)
            return self.render_to_response(self.get_context_data(
                form=form, contrato_form=contrato, adjuntar_contrato=True,
            ))
        if nuevo_contrato and nuevo_contrato.amoblado:
            return redirect(url_inventario_amoblado(nuevo_contrato))
        return redirect(self.get_success_url())

    def form_invalid(self, form):
        if self.request.POST.get("adjuntar_contrato") != "on" or not self.permite_contrato():
            return super().form_invalid(form)
        contrato = self.formulario_contrato(self.request.POST, self.request.FILES)
        return self.render_to_response(self.get_context_data(
            form=form, contrato_form=contrato, adjuntar_contrato=True,
        ))


class EditarPropiedadView(GestionPropiedadMixin, UpdateView):
    form_class = EditarPropiedadForm
    permission_required = "propiedades.change_propiedad"
    extra_context = {"titulo_formulario": "Editar propiedad"}

    def get_queryset(self):
        return propiedades_visibles(self.request.user)

    @transaction.atomic
    def form_valid(self, form):
        Propiedad.objects.select_for_update().get(pk=self.object.pk)
        if not self.get_queryset().filter(pk=self.object.pk).exists():
            raise PermissionDenied
        self.object = form.save(commit=False)
        # La edición general solo escribe campos incluidos en este formulario.
        self.object.save(update_fields=form.changed_data)
        return redirect(self.get_success_url())


class EstadoPropiedadView(OperacionPortafolioView):
    permiso = "propiedades.change_propiedad"
    form_class = EstadoPropiedadForm
    seccion = "propiedades"
    titulo = "Cambiar estado o modalidad"

    def get_initial(self):
        self.propiedad = get_object_or_404(self.inmuebles(), pk=self.kwargs["pk"])
        return {"estado": self.propiedad.estado}

    def propiedades_de_operacion(self, datos):
        return (self.propiedad.pk,)

    def guardar(self, datos):
        cambiar_estado(self.propiedad, datos["estado"], self.request.user)
        return reverse("propiedades:detalle", args=[self.propiedad.pk])


class TitularidadView(OperacionView):
    permiso = "propiedades.add_titularidad"
    form_class = TitularidadForm
    seccion = "propiedades"
    titulo = "Registrar titularidad"

    def get_form_kwargs(self):
        self.propiedad = get_object_or_404(Propiedad, pk=self.kwargs["pk"])
        return super().get_form_kwargs() | {"propiedad": self.propiedad}

    def guardar(self, datos):
        if datos["reemplazar"] and not self.request.user.has_perm("propiedades.change_titularidad"):
            raise PermissionDenied
        registrar_titularidad(self.propiedad, **datos)
        return reverse("propiedades:detalle", args=[self.propiedad.pk])
