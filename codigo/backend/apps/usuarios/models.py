from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models


class UsuarioManager(BaseUserManager):
    use_in_migrations = True

    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("El correo es obligatorio.")
        usuario = self.model(email=self.normalize_email(email).lower(), **extra_fields)
        usuario.set_password(password)
        usuario.save(using=self._db)
        return usuario

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.update(
            is_staff=True, is_superuser=True, rol=Usuario.Rol.ADMINISTRADOR
        )
        return self.create_user(email, password, **extra_fields)


class Usuario(AbstractUser):
    class Rol(models.TextChoices):
        ADMINISTRADOR = "administrador", "Administrador"
        PROPIETARIO = "propietario", "Propietario"
        CONTADOR = "contador", "Contador"

    username = None
    email = models.EmailField("correo electrónico", unique=True)
    cedula = models.CharField("cédula", max_length=10, unique=True)
    rol = models.CharField(max_length=13, choices=Rol.choices)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["cedula"]
    objects = UsuarioManager()
