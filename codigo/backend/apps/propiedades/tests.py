from datetime import timedelta
from decimal import Decimal
from secrets import token_urlsafe

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.usuarios.models import Usuario
from .models import Propiedad, Titularidad


class AccesoPropiedadesTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.password = token_urlsafe(24)
        cls.propietario = cls.crear_usuario(1, Usuario.Rol.PROPIETARIO)
        segundo = cls.crear_usuario(2, Usuario.Rol.PROPIETARIO)
        cls.contador = cls.crear_usuario(3, Usuario.Rol.CONTADOR)
        cls.administrador = cls.crear_usuario(4, Usuario.Rol.ADMINISTRADOR)
        hoy = timezone.localdate()
        for nombre, titular, inicio, fin in (
            ("Casa propia", cls.propietario, hoy, None),
            ("Casa ajena", segundo, hoy, None),
            ("Casa anterior", cls.propietario, hoy - timedelta(days=2), hoy - timedelta(days=1)),
            ("Casa futura", cls.propietario, hoy + timedelta(days=1), None),
        ):
            propiedad = Propiedad.objects.create(
                nombre=nombre,
                tipo_propiedad="Casa",
                superficie_m2=Decimal("80.00"),
                anio_adquisicion=2020,
                valor_adquisicion=Decimal("50000.00"),
                infraestructura="Sin detalles",
                estado=Propiedad.Estado.LIBRE,
            )
            Titularidad.objects.create(
                propietario=titular, propiedad=propiedad, fecha_inicio=inicio, fecha_fin=fin
            )

    @classmethod
    def crear_usuario(cls, numero, rol):
        return Usuario.objects.create_user(
            email=f"usuario{numero}@example.test",
            cedula=f"{numero:010}",
            password=cls.password,
            rol=rol,
        )

    def test_anonimo_es_enviado_al_acceso(self):
        listado = reverse("propiedades:listado")
        self.assertRedirects(self.client.get(listado), f"{reverse('usuarios:acceso')}?next={listado}")

    def test_acceso_por_correo_y_listado_de_titularidad_vigente(self):
        response = self.client.post(
            reverse("usuarios:acceso"),
            {"username": self.propietario.email.upper(), "password": self.password},
            follow=True,
        )
        self.assertContains(response, "Casa propia")
        self.assertContains(response, "Nueva propiedad")
        for nombre in ("Casa ajena", "Casa anterior", "Casa futura"):
            self.assertNotContains(response, nombre)

    def test_contador_no_accede_al_listado_operativo(self):
        self.client.force_login(self.contador)
        self.assertEqual(self.client.get(reverse("propiedades:listado")).status_code, 403)

    def test_administrador_ve_el_portafolio(self):
        self.client.force_login(self.administrador)
        response = self.client.get(reverse("propiedades:listado"))
        self.assertContains(response, "Casa propia")
        self.assertContains(response, "Casa ajena")
        self.assertNotContains(response, "Nueva propiedad")

    def test_administrador_crea_consulta_y_edita_desde_el_portal(self):
        administrador = Usuario.objects.create_superuser(
            email="admin@example.test", cedula="0000000005", password=self.password
        )
        self.client.force_login(administrador)
        alta = reverse("propiedades:nueva")

        response = self.client.get(reverse("propiedades:listado"))
        self.assertContains(response, f'href="{alta}"')
        self.assertContains(response, "Nueva propiedad")
        self.assertEqual(self.client.get(alta).status_code, 200)
        datos = {
            "nombre": "Casa registrada",
            "tipo_propiedad": "Casa",
            "superficie_m2": "90",
            "anio_adquisicion": "2021",
            "valor_adquisicion": "60000",
            "infraestructura": "Patio",
            "estado": Propiedad.Estado.LIBRE,
        }
        response = self.client.post(alta, datos)
        propiedad = Propiedad.objects.get(nombre="Casa registrada")
        detalle = reverse("propiedades:detalle", args=[propiedad.pk])
        editar = reverse("propiedades:editar", args=[propiedad.pk])

        self.assertRedirects(response, detalle)
        self.assertContains(self.client.get(detalle), "Patio")
        self.assertEqual(self.client.get(editar).status_code, 200)
        response = self.client.post(
            editar, dict(datos, nombre="Casa actualizada", estado=Propiedad.Estado.ANTICRESIS)
        )
        self.assertRedirects(response, detalle)
        propiedad.refresh_from_db()
        self.assertEqual(propiedad.nombre, "Casa actualizada")
        self.assertEqual(propiedad.estado, Propiedad.Estado.LIBRE)

    def test_el_detalle_respeta_titularidad_y_la_edicion_requiere_permiso(self):
        self.client.force_login(self.propietario)
        propia = Propiedad.objects.get(nombre="Casa propia")
        ajena = Propiedad.objects.get(nombre="Casa ajena")
        self.assertContains(
            self.client.get(reverse("propiedades:detalle", args=[propia.pk])), propia.nombre
        )
        self.assertEqual(
            self.client.get(reverse("propiedades:detalle", args=[ajena.pk])).status_code, 404
        )
        url = reverse("propiedades:editar", args=[propia.pk])
        self.assertEqual(self.client.get(url).status_code, 403)
        self.assertEqual(self.client.post(url, {"nombre": "Sin permiso"}).status_code, 403)

    def test_administrador_sin_permiso_no_puede_crear(self):
        self.client.force_login(self.administrador)
        self.assertEqual(self.client.post(reverse("propiedades:nueva")).status_code, 403)

    def test_filtro_por_estado_conserva_el_control_de_titularidad(self):
        self.client.force_login(self.propietario)
        listado = reverse("propiedades:listado")
        response = self.client.get(listado, {"estado": Propiedad.Estado.LIBRE})
        self.assertContains(response, "Casa propia")
        self.assertNotContains(response, "Casa ajena")
        response = self.client.get(listado, {"estado": Propiedad.Estado.RENTA_FIJA})
        self.assertNotContains(response, "Casa propia")
