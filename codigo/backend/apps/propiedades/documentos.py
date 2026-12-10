from pathlib import PurePath
from uuid import uuid4

from django.core.exceptions import ValidationError
from django.db import transaction


def validar_pdf(archivo):
    if archivo.size > 10 * 1024 * 1024:
        raise ValidationError("El PDF debe pesar como máximo 10 MB.")
    if (
        PurePath(archivo.name).suffix.lower() != ".pdf"
        or getattr(archivo, "content_type", "application/pdf") != "application/pdf"
    ):
        raise ValidationError("Adjunta un archivo PDF.")
    try:
        if archivo.read(5) != b"%PDF-":
            raise ValidationError("El archivo no tiene una cabecera PDF válida.")
    finally:
        archivo.seek(0)


def ruta_pdf(instancia, nombre):
    return f"{instancia._meta.app_label}/{uuid4().hex}.pdf"


def guardar_con_pdf(instancia, nombre_campo):
    archivo = getattr(instancia, nombre_campo)
    if archivo:
        validar_pdf(archivo.file)
    try:
        with transaction.atomic():
            instancia.save(force_insert=True)
    except Exception:
        if archivo and archivo._committed:
            archivo.storage.delete(archivo.name)
        raise
    return instancia
