from decimal import Decimal

from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import Q, Sum
from django.db.models.functions import Coalesce
from django.urls import reverse_lazy
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from core.permissions import CatalogoRequiredMixin

from .forms import CategoriaForm, ImpuestoForm, ProductoForm, UnidadMedidaForm
from .models import Categoria, Impuesto, Producto, UnidadMedida


class FormContextMixin:
    submit_label = "Guardar"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["submit_label"] = (
            "Guardar cambios" if getattr(self, "object", None) else self.submit_label
        )
        return context


class ProductoListView(CatalogoRequiredMixin, ListView):
    model = Producto
    template_name = "product/producto_list.html"
    context_object_name = "productos"
    paginate_by = 20

    def get_queryset(self):
        queryset = (
            super()
            .get_queryset()
            .select_related("categoria", "unidad_medida", "impuesto")
            .annotate(stock_total=Coalesce(Sum("existencias__cantidad"), Decimal("0")))
            .order_by("nombre", "id")
        )
        q = self.request.GET.get("q", "").strip()
        categoria = self.request.GET.get("categoria", "").strip()
        estado = self.request.GET.get("estado", "").strip()

        if q:
            queryset = queryset.filter(
                Q(sku__icontains=q)
                | Q(codigo_barras__icontains=q)
                | Q(nombre__icontains=q)
                | Q(descripcion__icontains=q)
            )
        if categoria.isdigit():
            queryset = queryset.filter(categoria_id=categoria)
        if estado == "activo":
            queryset = queryset.filter(activo=True)
        elif estado == "inactivo":
            queryset = queryset.filter(activo=False)

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["categorias"] = Categoria.objects.filter(activa=True)
        context["filtros"] = {
            "q": self.request.GET.get("q", ""),
            "categoria": self.request.GET.get("categoria", ""),
            "estado": self.request.GET.get("estado", ""),
        }
        return context


class ProductoDetailView(CatalogoRequiredMixin, DetailView):
    model = Producto
    template_name = "product/producto_detail.html"
    context_object_name = "producto"

    def get_queryset(self):
        return super().get_queryset().select_related("categoria", "unidad_medida", "impuesto")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["existencias"] = self.object.existencias.select_related("sucursal")
        context["movimientos"] = self.object.movimientos_inventario.select_related(
            "sucursal", "usuario"
        )[:10]
        return context


class ProductoCreateView(
    CatalogoRequiredMixin,
    FormContextMixin,
    SuccessMessageMixin,
    CreateView,
):
    model = Producto
    form_class = ProductoForm
    template_name = "product/producto_form.html"
    success_url = reverse_lazy("product:list")
    success_message = "El producto %(nombre)s se creó correctamente."
    submit_label = "Crear producto"


class ProductoUpdateView(
    CatalogoRequiredMixin,
    FormContextMixin,
    SuccessMessageMixin,
    UpdateView,
):
    model = Producto
    form_class = ProductoForm
    template_name = "product/producto_form.html"
    success_url = reverse_lazy("product:list")
    success_message = "El producto %(nombre)s se actualizó correctamente."


class CategoriaListView(CatalogoRequiredMixin, ListView):
    model = Categoria
    template_name = "product/categoria_list.html"
    context_object_name = "categorias"
    queryset = Categoria.objects.select_related("categoria_padre").order_by("nombre")


class CategoriaCreateView(
    CatalogoRequiredMixin,
    FormContextMixin,
    SuccessMessageMixin,
    CreateView,
):
    model = Categoria
    form_class = CategoriaForm
    template_name = "product/simple_form.html"
    success_url = reverse_lazy("product:categorias")
    success_message = "La categoría %(nombre)s se creó correctamente."
    submit_label = "Crear categoría"
    extra_context = {"form_title": "Nueva categoría", "cancel_url_name": "product:categorias"}


class CategoriaUpdateView(
    CatalogoRequiredMixin,
    FormContextMixin,
    SuccessMessageMixin,
    UpdateView,
):
    model = Categoria
    form_class = CategoriaForm
    template_name = "product/simple_form.html"
    success_url = reverse_lazy("product:categorias")
    success_message = "La categoría %(nombre)s se actualizó correctamente."
    extra_context = {"form_title": "Editar categoría", "cancel_url_name": "product:categorias"}


class UnidadMedidaListView(CatalogoRequiredMixin, ListView):
    model = UnidadMedida
    template_name = "product/unidad_list.html"
    context_object_name = "unidades"


class UnidadMedidaCreateView(
    CatalogoRequiredMixin,
    FormContextMixin,
    SuccessMessageMixin,
    CreateView,
):
    model = UnidadMedida
    form_class = UnidadMedidaForm
    template_name = "product/simple_form.html"
    success_url = reverse_lazy("product:unidades")
    success_message = "La unidad %(nombre)s se creó correctamente."
    submit_label = "Crear unidad"
    extra_context = {"form_title": "Nueva unidad de medida", "cancel_url_name": "product:unidades"}


class UnidadMedidaUpdateView(
    CatalogoRequiredMixin,
    FormContextMixin,
    SuccessMessageMixin,
    UpdateView,
):
    model = UnidadMedida
    form_class = UnidadMedidaForm
    template_name = "product/simple_form.html"
    success_url = reverse_lazy("product:unidades")
    success_message = "La unidad %(nombre)s se actualizó correctamente."
    extra_context = {"form_title": "Editar unidad de medida", "cancel_url_name": "product:unidades"}


class ImpuestoListView(CatalogoRequiredMixin, ListView):
    model = Impuesto
    template_name = "product/impuesto_list.html"
    context_object_name = "impuestos"


class ImpuestoCreateView(
    CatalogoRequiredMixin,
    FormContextMixin,
    SuccessMessageMixin,
    CreateView,
):
    model = Impuesto
    form_class = ImpuestoForm
    template_name = "product/simple_form.html"
    success_url = reverse_lazy("product:impuestos")
    success_message = "El impuesto %(nombre)s se creó correctamente."
    submit_label = "Crear impuesto"
    extra_context = {"form_title": "Nuevo impuesto", "cancel_url_name": "product:impuestos"}


class ImpuestoUpdateView(
    CatalogoRequiredMixin,
    FormContextMixin,
    SuccessMessageMixin,
    UpdateView,
):
    model = Impuesto
    form_class = ImpuestoForm
    template_name = "product/simple_form.html"
    success_url = reverse_lazy("product:impuestos")
    success_message = "El impuesto %(nombre)s se actualizó correctamente."
    extra_context = {"form_title": "Editar impuesto", "cancel_url_name": "product:impuestos"}
