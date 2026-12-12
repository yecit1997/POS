from django.contrib import messages
from django.contrib.messages.views import SuccessMessageMixin
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.views.generic import CreateView, DetailView, FormView, ListView

from apps.organization.models import Sucursal
from core.permissions import CajaRequiredMixin

from .forms import CerrarSesionForm, MovimientoCajaForm, SesionCajaForm
from .models import MovimientoCaja, SesionCaja


class SesionCajaListView(CajaRequiredMixin, ListView):
    model = SesionCaja
    template_name = "cash/sesion_list.html"
    context_object_name = "sesiones"
    paginate_by = 20

    def get_queryset(self):
        queryset = super().get_queryset().select_related("sucursal", "abierta_por", "cerrada_por")
        estado = self.request.GET.get("estado", "").strip()
        sucursal = self.request.GET.get("sucursal", "").strip()

        if estado in SesionCaja.Estado.values:
            queryset = queryset.filter(estado=estado)
        if sucursal.isdigit():
            queryset = queryset.filter(sucursal_id=sucursal)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["sesion_abierta"] = (
            SesionCaja.objects.filter(estado=SesionCaja.Estado.ABIERTA)
            .select_related("sucursal", "abierta_por")
            .first()
        )
        context["sucursales"] = Sucursal.objects.filter(activa=True)
        context["estados"] = SesionCaja.Estado.choices
        context["filtros"] = {
            "estado": self.request.GET.get("estado", ""),
            "sucursal": self.request.GET.get("sucursal", ""),
        }
        return context


class SesionCajaCreateView(CajaRequiredMixin, SuccessMessageMixin, CreateView):
    model = SesionCaja
    form_class = SesionCajaForm
    template_name = "cash/sesion_form.html"
    success_url = reverse_lazy("cash:list")
    success_message = "La caja de %(sucursal)s se abrió correctamente."

    def form_valid(self, form):
        form.instance.abierta_por = self.request.user
        return super().form_valid(form)


class SesionCajaDetailView(CajaRequiredMixin, DetailView):
    model = SesionCaja
    template_name = "cash/sesion_detail.html"
    context_object_name = "sesion"

    def get_queryset(self):
        return super().get_queryset().select_related("sucursal", "abierta_por", "cerrada_por")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["movimientos"] = self.object.movimientos.select_related("usuario", "venta")
        context["saldo_sistema"] = self.object.saldo_sistema
        return context


class SesionCajaCloseView(CajaRequiredMixin, FormView):
    template_name = "cash/sesion_cerrar.html"
    form_class = CerrarSesionForm

    def dispatch(self, request, *args, **kwargs):
        self.sesion = get_object_or_404(
            SesionCaja.objects.select_related("sucursal"), pk=kwargs["pk"]
        )
        if not self.sesion.esta_abierta:
            messages.info(request, "Esta sesión de caja ya está cerrada.")
            return redirect("cash:detail", pk=self.sesion.pk)
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["sesion"] = self.sesion
        context["saldo_sistema"] = self.sesion.saldo_sistema
        return context

    def get_initial(self):
        initial = super().get_initial()
        initial["monto_contado"] = self.sesion.saldo_sistema
        return initial

    def form_valid(self, form):
        try:
            diferencia = self.sesion.cerrar(
                monto_contado=form.cleaned_data["monto_contado"],
                usuario=self.request.user,
                notas=form.cleaned_data["notas"],
            )
        except ValidationError as exc:
            form.add_error(None, " ".join(exc.messages))
            return self.form_invalid(form)

        messages.success(
            self.request,
            f"Caja cerrada. Diferencia: ${diferencia:.2f}.",
        )
        return redirect("cash:detail", pk=self.sesion.pk)


class MovimientoCajaCreateView(CajaRequiredMixin, CreateView):
    model = MovimientoCaja
    form_class = MovimientoCajaForm
    template_name = "cash/movimiento_form.html"

    def dispatch(self, request, *args, **kwargs):
        self.sesion = get_object_or_404(
            SesionCaja.objects.select_related("sucursal"), pk=kwargs["pk"]
        )
        if not self.sesion.esta_abierta:
            messages.error(request, "No se pueden registrar movimientos en una caja cerrada.")
            return redirect("cash:detail", pk=self.sesion.pk)
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["sesion"] = self.sesion
        return context

    def form_valid(self, form):
        form.instance.sesion_caja = self.sesion
        form.instance.usuario = self.request.user
        response = super().form_valid(form)
        messages.success(self.request, "Movimiento de caja registrado.")
        return response

    def get_success_url(self):
        return reverse("cash:detail", kwargs={"pk": self.sesion.pk})
