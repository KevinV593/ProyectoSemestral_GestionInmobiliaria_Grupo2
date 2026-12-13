from datetime import date
from decimal import Decimal
import json
from secrets import token_urlsafe
from tempfile import TemporaryDirectory

from django.contrib.auth.models import Permission
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.contratos.models import Contrato, Inquilino
from apps.finanzas.models import InformeExterno, Liquidacion, Movimiento, Periodo, ReservaExterna
from apps.inventario.models import Bien, Incidencia, Inventario, Zona
from apps.usuarios.models import Usuario

from .models import Propiedad, Titularidad


class ModulosAdministradorTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = Usuario.objects.create_superuser(email="admin-modulos@example.test", cedula="0000000021")
        cls.propietario = Usuario.objects.create_user(
            email="propietario-modulos@example.test", cedula="0000000022", rol=Usuario.Rol.PROPIETARIO
        )
        cls.propiedad = Propiedad.objects.create(
            nombre="Inmueble de prueba", tipo_propiedad="Casa", superficie_m2=90,
            anio_adquisicion=2022, valor_adquisicion=60000, infraestructura="Patio", estado=Propiedad.Estado.LIBRE,
        )
        cls.inmueble_propio = Propiedad.objects.create(
            nombre="Inmueble del propietario", tipo_propiedad="Casa", superficie_m2=80,
            anio_adquisicion=2021, valor_adquisicion=50000, infraestructura="Patio", estado=Propiedad.Estado.LIBRE,
        )
        Titularidad.objects.create(
            propiedad=cls.inmueble_propio, propietario=cls.propietario, fecha_inicio=date(2020, 1, 1)
        )

    def setUp(self):
        self.client.force_login(self.admin)

    def test_registro_publico_crea_solo_propietarios(self):
        self.client.logout()
        ruta = reverse("usuarios:registro")
        clave = token_urlsafe(24)
        datos = {"nombres": "Ana", "apellidos": "Ejemplo", "cedula": "0900000123",
                 "email": "ANA@example.test", "clave": clave, "confirmacion": clave, "rol": "administrador"}
        respuesta = self.client.post(ruta, datos, follow=True)
        self.assertContains(respuesta, "Ya puedes ingresar")
        usuario = Usuario.objects.get(email="ana@example.test")
        self.assertEqual(usuario.rol, Usuario.Rol.PROPIETARIO)
        self.assertFalse(usuario.is_staff or usuario.is_superuser)
        self.assertTrue(self.client.login(email=usuario.email, password=clave))
        self.assertContains(self.client.post(ruta, datos), "ya están registrados")

    def test_registro_de_incidencia_con_fecha(self):
        ruta = reverse("inventario:incidencia")
        datos = {"propiedad": self.propiedad.pk, "descripcion": "Fuga ficticia"}
        self.assertContains(self.client.post(ruta, datos), 'name="fecha"')
        self.assertFalse(Incidencia.objects.exists())
        self.assertEqual(self.client.post(ruta, datos | {"fecha": "2026-12-08"}).status_code, 302)
        self.assertEqual(Incidencia.objects.get().fecha, date(2026, 12, 8))

    def test_informe_con_reservas_valida_todas_antes_de_guardar(self):
        ruta = reverse("finanzas:informe")
        datos = {"propiedad": self.propiedad.pk, "mes": "2026-12",
                 "administrador": "Administración ficticia", "monto_total": "800"}
        reserva = {"plataforma": "Ficticia", "entrada": "2026-12-08", "salida": "2026-12-12", "monto": "400"}
        respuesta = self.client.post(ruta, datos | {
            "reservas": json.dumps([reserva, reserva | {"salida": "2026-12-07"}]),
        })
        self.assertContains(respuesta, "Reserva 2")
        self.assertFalse(InformeExterno.objects.exists())
        self.assertFalse(ReservaExterna.objects.exists())
        self.assertEqual(self.client.post(ruta, datos | {
            "reservas": json.dumps([reserva, reserva]),
        }).status_code, 302)
        self.assertEqual(ReservaExterna.objects.filter(informe=InformeExterno.objects.get()).count(), 2)

    def test_contador_entra_al_consolidado_y_solamente_consulta_finanzas(self):
        clave = token_urlsafe(20)
        contador = Usuario.objects.create_user(
            email="contador-finanzas@example.test", cedula="0000000023",
            rol=Usuario.Rol.CONTADOR, password=clave,
        )
        # El rol conserva solo lectura incluso con permisos de escritura asignados.
        contador.user_permissions.set(Permission.objects.all())
        periodo = Periodo.objects.create(propiedad=self.propiedad, mes=date(2026, 12, 1))
        filtro = {"propiedad": self.propiedad.pk, "mes": "2026-12"}
        with TemporaryDirectory() as carpeta, override_settings(MEDIA_ROOT=carpeta):
            archivo = SimpleUploadedFile("prueba.pdf", b"%PDF-1.4\ncomprobante", content_type="application/pdf")
            movimiento = Movimiento.objects.create(
                periodo=periodo, fecha=date(2026, 12, 8), tipo="ingreso",
                concepto="Canon contable", monto=Decimal("130.00"), comprobante=archivo,
            )
            self.client.logout()
            destino = reverse("reportes:consolidado")
            respuesta = self.client.post(
                reverse("usuarios:acceso"), {"username": contador.email, "password": clave}
            )
            self.assertRedirects(respuesta, destino)
            self.assertRedirects(self.client.get(reverse("inicio")), destino)
            reporte = self.client.get(reverse("reportes:mensual"), filtro)
            self.assertEqual(reporte.context["totales"]["utilidad"], Decimal("130.00"))
            self.assertNotContains(reporte, "Cerrar mes")
            self.assertNotContains(reporte, "Exportar")
            movimientos = self.client.get(reverse("finanzas:movimientos"), filtro)
            self.assertContains(movimientos, "Canon contable")
            self.assertNotContains(movimientos, "Registrar movimiento")
            comprobante = self.client.get(reverse("finanzas:comprobante", args=[movimiento.pk]))
            self.assertTrue(b"".join(comprobante.streaming_content).startswith(b"%PDF"))
            self.assertEqual(self.client.get(reverse("finanzas:comisiones"), filtro).status_code, 200)
            self.assertEqual(self.client.get(reverse("reportes:exportar", args=["pdf"]), filtro).status_code, 403)
            for nombre in ("propiedades:listado", "contratos:listado", "inventario:listado"):
                self.assertEqual(self.client.get(reverse(nombre)).status_code, 403)
            for nombre in ("finanzas:nuevo", "finanzas:informe", "finanzas:reserva", "finanzas:calcular", "finanzas:configurar", "reportes:cerrar"):
                self.assertEqual(self.client.post(reverse(nombre), filtro).status_code, 403)

    def test_navegacion_y_acceso_por_rol(self):
        secciones = (
            "contratos:listado", "inventario:listado", "finanzas:movimientos",
            "finanzas:comisiones", "reportes:mensual",
        )
        for nombre in secciones:
            ruta = reverse(nombre)
            self.assertContains(self.client.get(reverse("propiedades:listado")), f'href="{ruta}"')
            self.assertEqual(self.client.get(ruta).status_code, 200)
        self.client.force_login(self.propietario)
        for nombre in secciones:
            ruta = reverse(nombre)
            self.assertContains(self.client.get(reverse("propiedades:listado")), f'href="{ruta}"')
            self.assertEqual(self.client.get(ruta).status_code, 200)
        for nombre in ("finanzas:calcular", "finanzas:configurar", "reportes:cerrar"):
            self.assertEqual(self.client.post(reverse(nombre)).status_code, 403)

    def test_carga_versionada_y_descarga_privada(self):
        def archivo(nombre, contenido):
            return SimpleUploadedFile(nombre, contenido, content_type="application/pdf")

        with TemporaryDirectory() as carpeta, override_settings(MEDIA_ROOT=carpeta):
            alta = reverse("contratos:nuevo")
            datos = dict(
                propiedad=self.propiedad.pk, modalidad="renta_fija", cedula_inquilino="0900000012",
                nombres_inquilino="Inquilino", apellidos_inquilino="Ficticio",
                inicio="2026-12-01",
            )
            self.assertContains(self.client.post(alta, dict(datos, documento=archivo("invalido.pdf", b"no PDF"))), "cabecera PDF")
            self.assertFalse(Contrato.objects.exists())
            self.assertRedirects(
                self.client.post(alta, dict(datos, documento=archivo("contrato.pdf", b"%PDF-1.4\noriginal"))),
                reverse("contratos:listado"),
            )
            contrato = Contrato.objects.get()
            self.assertEqual(contrato.inquilino.cedula, "0900000012")
            self.assertRedirects(
                self.client.post(
                    reverse("contratos:version", args=[contrato.pk]),
                    {"documento": archivo("renovado.pdf", b"%PDF-1.4\nrenovado"), "nueva_fecha_fin": "2027-12-01"},
                ),
                reverse("contratos:listado"),
            )
            self.assertEqual(list(contrato.versiones.values_list("numero", flat=True)), [2, 1])
            self.assertEqual(contrato.versiones.first().vigente_hasta, date(2027, 12, 1))
            self.assertIsNone(contrato.versiones.last().vigente_hasta)
            renovar = reverse("contratos:version", args=[contrato.pk])
            periodo = {"nueva_fecha_inicio": "2027-12-02", "nueva_fecha_fin": "2028-12-01"}
            self.assertContains(self.client.post(renovar, periodo | {
                "nueva_fecha_inicio": "2027-12-01", "documento": archivo("solapado.pdf", b"%PDF-1.4\nsolapado"),
            }), "al día siguiente")
            self.assertRedirects(self.client.post(renovar, periodo | {
                "documento": archivo("nueva-vigencia.pdf", b"%PDF-1.4\nnueva vigencia"),
            }), reverse("contratos:listado"))
            contrato.refresh_from_db()
            self.assertEqual(contrato.inicio, date(2026, 12, 1))
            ultima = contrato.versiones.first()
            self.assertEqual((ultima.vigente_desde, ultima.vigente_hasta), (date(2027, 12, 2), date(2028, 12, 1)))
            self.assertEqual(contrato.versiones.get(numero=2).vigente_hasta, date(2027, 12, 1))
            self.assertRedirects(self.client.post(alta, {
                "propiedad": self.inmueble_propio.pk, "modalidad": "renta_fija", "inicio": "2027-02-01",
                "inquilino": contrato.inquilino_id, "garantia": "150.00",
                "documento": archivo("otro.pdf", b"%PDF-1.4\notro"),
            }), reverse("contratos:listado"))
            self.assertEqual(Inquilino.objects.count(), 1)
            self.assertEqual(Contrato.objects.get(propiedad=self.inmueble_propio).garantia, Decimal("150.00"))
            ruta = reverse("contratos:descargar", args=[contrato.versiones.last().pk])
            respuesta = self.client.get(ruta)
            self.assertEqual(b"".join(respuesta.streaming_content), b"%PDF-1.4\noriginal")
            self.client.force_login(self.propietario)
            self.assertEqual(self.client.get(ruta).status_code, 404)
            Titularidad.objects.create(
                propiedad=self.propiedad, propietario=self.propietario, fecha_inicio=date(2020, 1, 1)
            )
            descarga = self.client.get(ruta)
            self.assertEqual(descarga.status_code, 200)
            self.assertTrue(b"".join(descarga.streaming_content).startswith(b"%PDF"))

    def test_propietario_autorizado_solo_opera_sobre_su_inmueble(self):
        self.client.force_login(self.propietario)
        alta = reverse("finanzas:nuevo")
        datos = {"fecha": "2026-12-08", "tipo": "ingreso", "concepto": "Canon", "monto": "800.00"}
        self.assertEqual(self.client.post(alta, dict(datos, propiedad=self.propiedad.pk)).status_code, 200)
        self.assertFalse(Movimiento.objects.exists())
        self.assertEqual(self.client.post(alta, dict(datos, propiedad=self.inmueble_propio.pk)).status_code, 302)
        reporte = reverse("reportes:mensual")
        filtro = {"propiedad": self.inmueble_propio.pk, "mes": "2026-12"}
        self.assertEqual(self.client.get(reporte, filtro).context["totales"]["ingresos"], Decimal("800.00"))
        ajeno = dict(filtro, propiedad=self.propiedad.pk)
        self.assertNotIn("totales", self.client.get(reporte, ajeno).context)
        self.assertEqual(self.client.get(reverse("reportes:exportar", args=["csv"]), ajeno).status_code, 400)
        respuesta = self.client.post(reverse("propiedades:nueva"), {
            "nombre": "Alta del propietario", "tipo_propiedad": "Casa", "superficie_m2": "75",
            "anio_adquisicion": "2022", "valor_adquisicion": "50000",
            "infraestructura": "Patio", "estado": "libre",
        })
        nueva = Propiedad.objects.get(nombre="Alta del propietario")
        self.assertRedirects(respuesta, reverse("propiedades:detalle", args=[nueva.pk]))
        self.assertEqual(nueva.titularidades.get().propietario, self.propietario)

    def test_editar_y_eliminar_movimientos_respeta_titularidad_y_cierre(self):
        alta = reverse("finanzas:nuevo")
        datos = {"fecha": "2026-12-08", "tipo": "ingreso", "concepto": "Canon", "monto": "800"}
        for inmueble in (self.propiedad, self.inmueble_propio):
            self.assertEqual(self.client.post(alta, datos | {"propiedad": inmueble.pk}).status_code, 302)
        propio = Movimiento.objects.get(periodo__propiedad=self.inmueble_propio)
        ajeno = Movimiento.objects.get(periodo__propiedad=self.propiedad)
        self.client.force_login(self.propietario)
        editar = reverse("finanzas:editar", args=[propio.pk])
        eliminar = reverse("finanzas:eliminar", args=[propio.pk])
        self.assertEqual(self.client.post(reverse("finanzas:editar", args=[ajeno.pk]), datos).status_code, 404)
        self.assertEqual(self.client.post(editar, datos | {"monto": "900"}).status_code, 302)
        propio.refresh_from_db()
        self.assertEqual(propio.monto, Decimal("900"))
        self.assertContains(self.client.get(eliminar), "Confirmar eliminación")
        self.assertTrue(Movimiento.objects.filter(pk=propio.pk).exists())
        self.assertEqual(self.client.post(eliminar).status_code, 302)
        self.assertFalse(Movimiento.objects.filter(pk=propio.pk).exists())
        self.assertEqual(self.client.post(alta, datos | {
            "propiedad": self.inmueble_propio.pk, "monto": "900",
        }).status_code, 302)
        propio = Movimiento.objects.get(periodo__propiedad=self.inmueble_propio)
        editar = reverse("finanzas:editar", args=[propio.pk])
        eliminar = reverse("finanzas:eliminar", args=[propio.pk])

        from apps.finanzas.services import cerrar_periodo

        cerrar_periodo(self.inmueble_propio, propio.periodo.mes, self.admin)
        for ruta in (editar, eliminar):
            self.assertContains(self.client.post(ruta, datos), "El período está cerrado.")
        self.assertEqual(Movimiento.objects.get(pk=propio.pk).monto, Decimal("900"))

        self.client.force_login(self.admin)
        self.assertEqual(self.client.post(reverse("finanzas:eliminar", args=[ajeno.pk])).status_code, 302)
        self.assertFalse(Movimiento.objects.filter(pk=ajeno.pk).exists())

    def test_alta_del_propietario_guarda_propiedad_y_contrato_juntos(self):
        # La cuenta del propietario no necesita permisos adicionales para estas dos altas.
        self.client.force_login(self.propietario)
        ruta = reverse("propiedades:nueva")
        formulario = self.client.get(ruta)
        self.assertContains(formulario, 'type="date" name="contrato-inicio"')
        self.assertContains(formulario, 'type="date" name="contrato-fin"')
        datos = {
            "nombre": "Casa con contrato", "tipo_propiedad": "Casa", "superficie_m2": "75",
            "anio_adquisicion": "2022", "valor_adquisicion": "50000", "infraestructura": "Patio",
            "estado": "renta_fija", "adjuntar_contrato": "on", "contrato-modalidad": "renta_fija",
            "contrato-cedula_inquilino": "0900000012", "contrato-nombres_inquilino": "Inquilino",
            "contrato-apellidos_inquilino": "Ficticio", "contrato-inicio": "2026-12-01",
            "contrato-propiedad": self.propiedad.pk, "contrato-amoblado": "si",
        }
        with TemporaryDirectory() as carpeta, override_settings(MEDIA_ROOT=carpeta):
            respuesta = self.client.post(ruta, datos | {"tipo_propiedad": "Otro valor"})
            self.assertIn("tipo_propiedad", respuesta.context["form"].errors)
            self.assertFalse(Propiedad.objects.filter(nombre=datos["nombre"]).exists())
            invalido = SimpleUploadedFile("contrato.pdf", b"invalido", content_type="application/pdf")
            respuesta = self.client.post(ruta, datos | {"contrato-documento": invalido})
            self.assertContains(respuesta, "cabecera PDF")
            self.assertFalse(Propiedad.objects.filter(nombre=datos["nombre"]).exists())
            incompatible = SimpleUploadedFile("contrato.pdf", b"%PDF-1.4\ncontrato", content_type="application/pdf")
            respuesta = self.client.post(ruta, datos | {
                "contrato-modalidad": "renta_temporal", "contrato-documento": incompatible,
            })
            self.assertContains(respuesta, "La modalidad del contrato debe coincidir")
            self.assertFalse(Propiedad.objects.filter(nombre=datos["nombre"]).exists())
            anticresis = SimpleUploadedFile("contrato.pdf", b"%PDF-1.4\ncontrato", content_type="application/pdf")
            respuesta = self.client.post(ruta, datos | {
                "contrato-monto_anticresis": "100.00", "contrato-documento": anticresis,
            })
            self.assertContains(respuesta, "el monto de anticresis debe ser cero")
            self.assertFalse(Propiedad.objects.filter(nombre=datos["nombre"]).exists())
            valido = SimpleUploadedFile("contrato.pdf", b"%PDF-1.4\ncontrato", content_type="application/pdf")
            datos.pop("contrato-modalidad")
            respuesta = self.client.post(ruta, datos | {"contrato-documento": valido})
            inmueble = Propiedad.objects.get(nombre=datos["nombre"])
            self.assertEqual(inmueble.titularidades.get().propietario, self.propietario)
            contrato = Contrato.objects.get(propiedad=inmueble)
            self.assertEqual(contrato.modalidad, Propiedad.Estado.RENTA_FIJA)
            self.assertEqual(contrato.monto_anticresis, Decimal("0.00"))
            self.assertEqual(contrato.versiones.get().numero, 1)
            inventario = Inventario.objects.get(contrato=contrato)
            inventarios = reverse("inventario:listado")
            destino = f"{inventarios}?propiedad={inmueble.pk}&inventario={inventario.pk}"
            self.assertRedirects(respuesta, destino)
            self.assertContains(self.client.get(destino), "Inventario de entrega amoblada")
            otra = Inventario.objects.create(propiedad=self.propiedad)
            respuesta = self.client.post(reverse("inventario:zona"), {"inventario": otra.pk, "nombre": "Ajena"})
            self.assertEqual(respuesta.status_code, 200)
            self.assertFalse(Zona.objects.filter(inventario=otra).exists())
            respuesta = self.client.post(reverse("inventario:zona"), {"inventario": inventario.pk, "nombre": "Sala"})
            self.assertRedirects(respuesta, destino)
            zona = inventario.zonas.get()
            alta_cosa = reverse("inventario:bien")
            datos_cosa = {"zona": zona.pk, "nombre": "Sofá", "precio": "250.00", "cantidad": 1}
            respuesta = self.client.post(alta_cosa, datos_cosa | {"estado": "Otro estado"})
            self.assertIn("estado", respuesta.context["form"].errors)
            self.assertFalse(Bien.objects.filter(zona=zona).exists())
            respuesta = self.client.post(alta_cosa, datos_cosa | {"estado": "Bueno"})
            self.assertRedirects(respuesta, destino)
            self.assertContains(self.client.get(destino), "Sofá")
            self.assertContains(self.client.get(destino), "Confirmar registro")
            self.assertContains(self.client.get(alta_cosa), 'list="nombres-cosas"')
            cosa = Bien.objects.get(zona=zona)
            editar = reverse("inventario:editar_bien", args=[cosa.pk])
            eliminar = reverse("inventario:eliminar_bien", args=[cosa.pk])
            self.assertRedirects(
                self.client.post(editar, datos_cosa | {"cantidad": 2, "estado": "Regular"}), destino,
            )
            cosa.refresh_from_db()
            self.assertEqual((cosa.cantidad, cosa.estado), (2, "Regular"))
            self.assertContains(self.client.get(eliminar), "Confirmar eliminación")
            self.assertTrue(Bien.objects.filter(pk=cosa.pk).exists())
            self.assertRedirects(self.client.post(eliminar), destino)
            self.assertFalse(Bien.objects.filter(pk=cosa.pk).exists())

            alta_contrato = reverse("contratos:nuevo")
            datos_contrato = {
                "modalidad": "renta_fija", "cedula_inquilino": "0900000012", "inicio": "2026-12-01",
                "nombres_inquilino": "Inquilino", "apellidos_inquilino": "Ficticio",
            }
            pdf = SimpleUploadedFile("otro.pdf", b"%PDF-1.4\notro", content_type="application/pdf")
            respuesta = self.client.post(alta_contrato, datos_contrato | {"propiedad": self.propiedad.pk, "documento": pdf})
            self.assertEqual(respuesta.status_code, 200)
            self.assertFalse(Contrato.objects.filter(propiedad=self.propiedad).exists())
            pdf = SimpleUploadedFile("otro.pdf", b"%PDF-1.4\notro", content_type="application/pdf")
            respuesta = self.client.post(alta_contrato, datos_contrato | {"propiedad": self.inmueble_propio.pk, "documento": pdf})
            self.assertRedirects(respuesta, reverse("contratos:listado"))
            self.assertTrue(Contrato.objects.filter(propiedad=self.inmueble_propio).exists())

    def test_inventario_valorizado_y_cambio_de_modalidad(self):
        propiedad = self.propiedad
        respuesta = self.client.post(reverse("propiedades:estado", args=[propiedad.pk]), {"estado": "renta_fija"})
        self.assertRedirects(respuesta, reverse("propiedades:detalle", args=[propiedad.pk]))
        self.assertEqual(propiedad.historial_estado.get().anterior, "libre")
        self.assertRedirects(
            self.client.post(reverse("inventario:nuevo"), {"propiedad": propiedad.pk}),
            reverse("inventario:listado"),
        )
        self.assertRedirects(
            self.client.post(reverse("inventario:zona"), {"inventario": Inventario.objects.get().pk, "nombre": "Cocina"}),
            reverse("inventario:listado"),
        )
        self.assertRedirects(
            self.client.post(reverse("inventario:bien"), {"zona": Zona.objects.get().pk, "nombre": "Silla", "precio": "12.50", "cantidad": 2, "estado": "Bueno"}),
            reverse("inventario:listado"),
        )
        self.assertEqual(Bien.objects.get().valor, Decimal("25.00"))

    def test_liquidacion_exportacion_y_bloqueo_mensual(self):
        propiedad = self.propiedad.pk
        filtro = {"propiedad": propiedad, "mes": "2026-12"}
        movimiento = {"propiedad": propiedad, "fecha": "2026-12-08", "tipo": "ingreso", "concepto": "Canon", "monto": "800.00"}
        informe = dict(filtro, administrador="Administración ficticia", monto_total="800.00")
        self.assertEqual(self.client.post(reverse("finanzas:nuevo"), movimiento).status_code, 302)
        self.assertEqual(self.client.post(reverse("finanzas:informe"), informe).status_code, 302)
        reserva = {
            "informe": InformeExterno.objects.get().pk, "plataforma": "Plataforma ficticia",
            "entrada": "2026-12-08", "salida": "2026-12-12", "monto": "800.00",
        }
        self.assertEqual(self.client.post(reverse("finanzas:reserva"), reserva).status_code, 302)
        self.assertEqual(self.client.post(reverse("finanzas:configurar"), {"propiedad": propiedad, "porcentaje": "25",}).status_code, 302)
        calculo = dict(filtro, base="1.00")
        self.assertEqual(self.client.post(reverse("finanzas:calcular"), calculo).status_code, 302)
        self.assertEqual(Liquidacion.objects.get().base, Decimal("800.00"))
        self.assertEqual(Liquidacion.objects.get().monto, Decimal("200.00"))
        self.assertEqual(self.client.post(reverse("finanzas:nuevo"), movimiento | {
            "tipo": "egreso", "monto": "50.00",
        }).status_code, 302)
        self.assertEqual(self.client.post(reverse("reportes:cerrar"), dict(filtro, confirmar="on")).status_code, 302)
        periodo = Periodo.objects.get(mes=date(2026, 12, 1))
        self.assertEqual(periodo.cerrado_por, self.admin)
        for nombre, datos in (
            ("finanzas:nuevo", movimiento), ("finanzas:calcular", calculo),
            ("finanzas:informe", informe), ("finanzas:reserva", reserva),
        ):
            self.assertContains(self.client.post(reverse(nombre), datos), "período está cerrado")
        self.assertEqual(Movimiento.objects.count(), 2)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Movimiento.objects.filter(periodo=periodo).update(monto=Decimal("1.00"))
        with self.assertRaises(IntegrityError), transaction.atomic():
            ReservaExterna.objects.all().delete()
        csv = self.client.get(reverse("reportes:exportar", args=["csv"]), filtro)
        self.assertContains(csv, "800.00,50.00,200.00,550.00")
        consolidado = self.client.get(reverse("reportes:consolidado"), {"mes": "2026-12"})
        self.assertEqual(consolidado.context["totales"]["utilidad"], Decimal("550.00"))
        pdf = self.client.get(reverse("reportes:exportar", args=["pdf"]), filtro)
        self.assertTrue(b"".join(pdf.streaming_content).startswith(b"%PDF"))
        excel = self.client.get(reverse("reportes:exportar", args=["xlsx"]), filtro)
        self.assertTrue(b"".join(excel.streaming_content).startswith(b"PK"))
