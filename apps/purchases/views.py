from django.contrib import messages
from django.contrib.messages.views import SuccessMessageMixin
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import CreateView, DetailView, ListView, UpdateView
from django.views.generic.detail import SingleObjectMixin

from apps.organization.models import Sucursal
from apps.product.models import Producto
from core.permissions import ComprasRequiredMixin

from .forms import CompraForm, DetalleCompraFormSet, ProveedorForm
from .models import Compra, Proveedor
from .services import cancelar_compra, recibir_compra


class CompraListView(ComprasRequiredMixin, ListView):
    model = Compra
    template_name = "purchases/compra_list.html"
    context_object_name = "compras"
    paginate_by = 20

    def get_queryset(self):
        queryset = super().get_queryset().select_related("proveedor", "sucursal", "usuario")
        q = self.request.GET.get("q", "").strip()
        estado = self.request.GET.get("estado", "").strip()
        sucursal = self.request.GET.get("sucursal", "").strip()

        if q:
            queryset = queryset.filter(
                Q(folio__icontains=q)
                | Q(proveedor__nombre__icontains=q)
                | Q(proveedor__rfc__icontains=q)
            )
        if estado in Compra.Estado.values:
            queryset = queryset.filter(estado=estado)
        if sucursal.isdigit():
            queryset = queryset.filter(sucursal_id=sucursal)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["estados"] = Compra.Estado.choices
        context["sucursales"] = Sucursal.objects.filter(activa=True)
        context["filtros"] = {
            "q": self.request.GET.get("q", ""),
            "estado": self.request.GET.get("estado", ""),
            "sucursal": self.request.GET.get("sucursal", ""),
        }
        return context


class CompraDetailView(ComprasRequiredMixin, DetailView):
    model = Compra
    template_name = "purchases/compra_detail.html"
    context_object_name = "compra"

    def get_queryset(self):
        return super().get_queryset().select_related("proveedor", "sucursal", "usuario")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["detalles"] = self.object.detalles.select_related("producto")
        return context


class CompraFormsetMixin:
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def get_formset(self, data=None, instance=None):
        return DetalleCompraFormSet(data=data, instance=instance, prefix="detalles")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.setdefault("formset", self.get_formset(instance=self.object))
        context["costos_json"] = {
            str(producto.pk): str(producto.costo)
            for producto in Producto.objects.filter(activo=True)
        }
        return context


class CompraCreateView(ComprasRequiredMixin, CompraFormsetMixin, CreateView):
    model = Compra
    form_class = CompraForm
    template_name = "purchases/compra_form.html"

    def post(self, request, *args, **kwargs):
        self.object = None
        form = self.get_form()
        formset = self.get_formset(data=request.POST)

        if form.is_valid() and formset.is_valid():
            compra = form.save(commit=False)
            compra.usuario = request.user
            compra.save()
            formset.instance = compra
            formset.save()
            messages.success(request, f"La compra {compra.folio} se creó correctamente.")
            return redirect("purchases:detail", pk=compra.pk)

        return self.render_to_response(self.get_context_data(form=form, formset=formset))


class CompraUpdateView(ComprasRequiredMixin, CompraFormsetMixin, UpdateView):
    model = Compra
    form_class = CompraForm
    template_name = "purchases/compra_form.html"

    def dispatch(self, request, *args, **kwargs):
        self.object = self.get_object()
        if self.object.estado != Compra.Estado.BORRADOR:
            messages.error(request, "Solo se pueden editar compras en borrador.")
            return redirect("purchases:detail", pk=self.object.pk)
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        formset = self.get_formset(data=self.request.POST, instance=self.object)
        if formset.is_valid():
            self.object = form.save()
            formset.instance = self.object
            formset.save()
            messages.success(self.request, f"La compra {self.object.folio} se actualizó.")
            return redirect("purchases:detail", pk=self.object.pk)
        return self.render_to_response(self.get_context_data(form=form, formset=formset))


class CompraReceiveView(ComprasRequiredMixin, SingleObjectMixin, View):
    model = Compra

    def post(self, request, *args, **kwargs):
        compra = self.get_object()
        try:
            recibir_compra(compra, usuario=request.user)
        except ValidationError as exc:
            messages.error(request, " ".join(exc.messages))
        else:
            messages.success(
                request, f"La compra {compra.folio} se recibió y el stock se actualizó."
            )
        return redirect("purchases:detail", pk=compra.pk)


class CompraCancelView(ComprasRequiredMixin, SingleObjectMixin, View):
    model = Compra

    def post(self, request, *args, **kwargs):
        compra = self.get_object()
        try:
            cancelar_compra(compra, usuario=request.user)
        except ValidationError as exc:
            messages.error(request, " ".join(exc.messages))
        else:
            messages.success(request, f"La compra {compra.folio} se canceló.")
        return redirect("purchases:detail", pk=compra.pk)


class ProveedorListView(ComprasRequiredMixin, ListView):
    model = Proveedor
    template_name = "purchases/proveedor_list.html"
    context_object_name = "proveedores"
    paginate_by = 20

    def get_queryset(self):
        queryset = super().get_queryset()
        q = self.request.GET.get("q", "").strip()
        estado = self.request.GET.get("estado", "").strip()

        if q:
            queryset = queryset.filter(
                Q(nombre__icontains=q)
                | Q(rfc__icontains=q)
                | Q(contacto__icontains=q)
                | Q(telefono__icontains=q)
            )
        if estado == "activo":
            queryset = queryset.filter(activo=True)
        elif estado == "inactivo":
            queryset = queryset.filter(activo=False)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["filtros"] = {
            "q": self.request.GET.get("q", ""),
            "estado": self.request.GET.get("estado", ""),
        }
        return context


class ProveedorCreateView(
    ComprasRequiredMixin,
    SuccessMessageMixin,
    CreateView,
):
    model = Proveedor
    form_class = ProveedorForm
    template_name = "purchases/proveedor_form.html"
    success_url = reverse_lazy("purchases:proveedores")
    success_message = "El proveedor %(nombre)s se creó correctamente."


class ProveedorUpdateView(
    ComprasRequiredMixin,
    SuccessMessageMixin,
    UpdateView,
):
    model = Proveedor
    form_class = ProveedorForm
    template_name = "purchases/proveedor_form.html"
    success_url = reverse_lazy("purchases:proveedores")
    success_message = "El proveedor %(nombre)s se actualizó correctamente."
