from django.contrib import messages
from django.db.models import F, Q
from django.urls import reverse_lazy
from django.views.generic import CreateView, ListView

from core.permissions import InventarioRequiredMixin

from .forms import MovimientoInventarioForm
from .models import Existencia, MovimientoInventario


class ExistenciaListView(InventarioRequiredMixin, ListView):
    model = Existencia
    template_name = "inventory/existencia_list.html"
    context_object_name = "existencias"
    paginate_by = 25

    def get_queryset(self):
        queryset = (
            super().get_queryset().select_related("producto", "producto__unidad_medida", "sucursal")
        )
        q = self.request.GET.get("q", "").strip()
        sucursal = self.request.GET.get("sucursal", "").strip()
        bajo = self.request.GET.get("bajo", "").strip()

        if q:
            queryset = queryset.filter(
                Q(producto__sku__icontains=q)
                | Q(producto__nombre__icontains=q)
                | Q(producto__codigo_barras__icontains=q)
            )
        if sucursal.isdigit():
            queryset = queryset.filter(sucursal_id=sucursal)
        if bajo == "1":
            queryset = queryset.filter(cantidad__lte=F("producto__stock_minimo"))

        return queryset.order_by("producto__nombre", "sucursal__nombre")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["sucursales"] = self.model._meta.get_field("sucursal").related_model.objects.filter(
            activa=True
        )
        context["filtros"] = {
            "q": self.request.GET.get("q", ""),
            "sucursal": self.request.GET.get("sucursal", ""),
            "bajo": self.request.GET.get("bajo", ""),
        }
        return context


class MovimientoListView(InventarioRequiredMixin, ListView):
    model = MovimientoInventario
    template_name = "inventory/movimiento_list.html"
    context_object_name = "movimientos"
    paginate_by = 30

    def get_queryset(self):
        queryset = super().get_queryset().select_related("producto", "sucursal", "usuario")
        q = self.request.GET.get("q", "").strip()
        tipo = self.request.GET.get("tipo", "").strip()
        sucursal = self.request.GET.get("sucursal", "").strip()
        producto = self.request.GET.get("producto", "").strip()

        if q:
            queryset = queryset.filter(
                Q(producto__sku__icontains=q)
                | Q(producto__nombre__icontains=q)
                | Q(referencia__icontains=q)
            )
        if tipo in MovimientoInventario.Tipo.values:
            queryset = queryset.filter(tipo=tipo)
        if sucursal.isdigit():
            queryset = queryset.filter(sucursal_id=sucursal)
        if producto.isdigit():
            queryset = queryset.filter(producto_id=producto)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["tipos"] = MovimientoInventario.Tipo.choices
        context["sucursales"] = self.model._meta.get_field("sucursal").related_model.objects.filter(
            activa=True
        )
        context["filtros"] = {
            "q": self.request.GET.get("q", ""),
            "tipo": self.request.GET.get("tipo", ""),
            "sucursal": self.request.GET.get("sucursal", ""),
            "producto": self.request.GET.get("producto", ""),
        }
        return context


class MovimientoCreateView(InventarioRequiredMixin, CreateView):
    model = MovimientoInventario
    form_class = MovimientoInventarioForm
    template_name = "inventory/movimiento_form.html"
    success_url = reverse_lazy("inventory:movimientos")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def form_valid(self, form):
        form.instance.usuario = self.request.user
        response = super().form_valid(form)
        messages.success(
            self.request,
            f"Movimiento registrado. Existencia resultante: {form.instance.existencia_resultante}.",
        )
        return response
