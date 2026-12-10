from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.forms import AdminUserCreationForm, UserChangeForm

from .models import Usuario


class AltaUsuarioForm(AdminUserCreationForm):
    class Meta(AdminUserCreationForm.Meta):
        model = Usuario
        fields = ("email", "cedula", "rol")

    def clean_email(self):
        return self.cleaned_data["email"].lower()


class EdicionUsuarioForm(UserChangeForm):
    class Meta(UserChangeForm.Meta):
        model = Usuario

    def clean_email(self):
        return self.cleaned_data["email"].lower()


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    add_form = AltaUsuarioForm
    form = EdicionUsuarioForm
    ordering = ("email",)
    list_display = ("email", "cedula", "rol", "is_active")
    search_fields = ("email", "cedula", "first_name", "last_name")
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Identificación", {"fields": ("cedula", "first_name", "last_name", "rol")}),
        ("Permisos", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Fechas", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (None, {"fields": ("email", "cedula", "rol", "password1", "password2", "usable_password")}),
    )
