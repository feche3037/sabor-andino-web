from django import forms
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.forms import UserChangeForm
from .models import Usuario


class UsuarioAdminForm(UserChangeForm):
    """Evita activar desde /admin una cuenta que no fue aprobada (antes daba IntegrityError)."""

    class Meta(UserChangeForm.Meta):
        model = Usuario

    def clean(self):
        datos = super().clean()
        if datos.get("is_active") and self.instance.estado != Usuario.Estado.APROBADO:
            raise forms.ValidationError(
                "Esta cuenta todavía no fue aprobada. Aprobala desde Usuarios → Solicitudes de acceso "
                "eligiendo el rol: al aprobarla se activa sola."
            )
        return datos


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    form = UsuarioAdminForm
    list_display = ("username", "email", "rol", "estado", "is_active", "is_superuser")
    readonly_fields = ("estado",)
    fieldsets = UserAdmin.fieldsets + (("Sabor Andino", {"fields": ("estado", "rol", "puesto")}),)

    def has_module_permission(self, request):
        return request.user.is_superuser

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_add_permission(self, request):
        # Las altas pasan por registro; el primer administrador usa createsuperuser.
        return False

    def has_delete_permission(self, request, obj=None):
        return False
