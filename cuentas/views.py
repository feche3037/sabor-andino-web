from django.contrib import messages
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.decorators.http import require_POST
from .forms import RegistroForm, AccesoForm, PerfilForm
from .models import Usuario
from .services import resolver_solicitud, actualizar_acceso, puede_gestionar


class AccesoView(LoginView):
    template_name = "cuentas/login.html"
    authentication_form = AccesoForm
    redirect_authenticated_user = True


def registro(request):
    if request.user.is_authenticated:
        return redirect("inicio:home")
    form = RegistroForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                form.save()
        except IntegrityError:
            form.add_error(
                None, "El usuario o correo ya fue registrado. Revisá los datos."
            )
        else:
            return redirect("cuentas:pendiente")
    return render(request, "cuentas/registro.html", {"form": form})


def pendiente(request):
    return render(request, "cuentas/pendiente.html")


@login_required
def solicitudes(request):
    if not puede_gestionar(request.user):
        raise PermissionDenied
    return render(
        request,
        "cuentas/solicitudes.html",
        {
            "solicitudes": Usuario.objects.filter(estado="pendiente").order_by("date_joined"),
            "roles": Usuario.Rol.choices,
        },
    )


@login_required
@require_POST
def resolver(request, pk):
    if not puede_gestionar(request.user):
        raise PermissionDenied
    get_object_or_404(Usuario, pk=pk)
    accion = request.POST.get("accion")
    if accion not in ("aprobar", "rechazar"):
        raise PermissionDenied
    try:
        changed = resolver_solicitud(
            usuario_id=pk,
            aprobar=accion == "aprobar",
            administrador=request.user,
            rol=request.POST.get("rol", ""),
        )
    except ValueError as error:
        messages.error(request, str(error))
        return redirect("cuentas:solicitudes")
    messages.success(
        request,
        "Solicitud resuelta." if changed else "La solicitud ya había sido resuelta.",
    )
    return redirect("cuentas:solicitudes")


@login_required
def usuarios(request):
    """Usuarios aprobados, con su rol y estado (HU03)."""
    if not puede_gestionar(request.user):
        raise PermissionDenied
    return render(
        request,
        "cuentas/usuarios.html",
        {
            "usuarios": Usuario.objects.filter(estado="aprobado", is_superuser=False).order_by("last_name", "first_name"),
            "roles": Usuario.Rol.choices,
        },
    )


@login_required
@require_POST
def modificar_usuario(request, pk):
    if not puede_gestionar(request.user):
        raise PermissionDenied
    get_object_or_404(Usuario, pk=pk)
    try:
        cambio = actualizar_acceso(
            usuario_id=pk,
            rol=request.POST.get("rol", ""),
            activo=request.POST.get("activo") == "si",
            administrador=request.user,
        )
    except ValueError as error:
        messages.error(request, str(error))
    else:
        messages.success(request, "Usuario actualizado." if cambio else "No había cambios para guardar.")
    return redirect("cuentas:usuarios")


@login_required
def perfil(request):
    """Ver y editar los datos propios (HU04)."""
    form = PerfilForm(request.POST or None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Tus datos se guardaron.")
        return redirect("cuentas:perfil")
    return render(request, "cuentas/perfil.html", {"form": form})


class CambiarClaveView(auth_views.PasswordChangeView):
    template_name = "cuentas/cambiar_clave.html"
    success_url = reverse_lazy("cuentas:perfil")

    def form_valid(self, form):
        messages.success(self.request, "Tu contraseña se cambió.")
        return super().form_valid(form)
