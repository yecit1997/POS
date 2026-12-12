from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views import View
from django.views.generic import CreateView, DetailView, ListView, UpdateView
from django.views.generic.detail import SingleObjectMixin

from apps.organization.models import Sucursal
from apps.product.models import Producto
from core.permissions import VentasRequiredMixin

from .forms import DetalleVentaFormSet, PagoForm, VentaForm
from .models import Pago, Venta
from .services import cancelar_venta, confirmar_venta


class VentaListView(VentasRequiredMixin, ListView):
    model = Venta
    template_name = "sales/venta_list.html"
    context_object_name = "ventas"
    paginate_by = 20

    def get_queryset(self):
        queryset = super().get_queryset().select_related("sucursal", "cliente", "usuario")
        user = self.request.user
        if user.sucursal_id and user.rol in {"cajero", "vendedor"}:
            queryset = queryset.filter(sucursal=user.sucursal)

        q = self.request.GET.get("q", "").strip()
        estado = self.request.GET.get("estado", "").strip()
        sucursal = self.request.GET.get("sucursal", "").strip()

        if q:
            queryset = queryset.filter(
                Q(folio__icontains=q)
                | Q(cliente__nombre__icontains=q)
                | Q(cliente__apellido__icontains=q)
            )
        if estado in Venta.Estado.values:
            queryset = queryset.filter(estado=estado)
        if sucursal.isdigit():
            queryset = queryset.filter(sucursal_id=sucursal)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["estados"] = Venta.Estado.choices
        context["sucursales"] = Sucursal.objects.filter(activa=True)
        context["filtros"] = {
            "q": self.request.GET.get("q", ""),
            "estado": self.request.GET.get("estado", ""),
            "sucursal": self.request.GET.get("sucursal", ""),
        }
        return context


class VentaDetailView(VentasRequiredMixin, DetailView):
    model = Venta
    template_name = "sales/venta_detail.html"
    context_object_name = "venta"

    def get_queryset(self):
        return super().get_queryset().select_related("sucursal", "cliente", "usuario")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["detalles"] = self.object.detalles.select_related("producto")
        context["pagos"] = self.object.pagos.all()
        context["saldo"] = self.object.saldo_pendiente
        return context


class VentaFormsetMixin:
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def get_formset(self, data=None, instance=None):
        return DetalleVentaFormSet(data=data, instance=instance, prefix="detalles")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.setdefault("formset", self.get_formset(instance=self.object))
        context["precios_json"] = {
            str(producto.pk): str(producto.precio_venta)
            for producto in Producto.objects.filter(activo=True)
        }
        return context


class VentaCreateView(VentasRequiredMixin, VentaFormsetMixin, CreateView):
    model = Venta
    form_class = VentaForm
    template_name = "sales/venta_form.html"

    def get_initial(self):
        initial = super().get_initial()
        cliente = self.request.GET.get("cliente", "")
        if cliente.isdigit():
            initial["cliente"] = cliente
        return initial

    def post(self, request, *args, **kwargs):
        self.object = None
        form = self.get_form()
        formset = self.get_formset(data=request.POST)

        if form.is_valid() and formset.is_valid():
            venta = form.save(commit=False)
            venta.usuario = request.user
            venta.save()
            formset.instance = venta
            formset.save()
            messages.success(request, f"La venta {venta.folio} se creó correctamente.")
            return redirect("sales:detail", pk=venta.pk)

        return self.render_to_response(self.get_context_data(form=form, formset=formset))


class VentaUpdateView(VentasRequiredMixin, VentaFormsetMixin, UpdateView):
    model = Venta
    form_class = VentaForm
    template_name = "sales/venta_form.html"

    def dispatch(self, request, *args, **kwargs):
        self.object = self.get_object()
        if self.object.estado != Venta.Estado.BORRADOR:
            messages.error(request, "Solo se pueden editar ventas en borrador.")
            return redirect("sales:detail", pk=self.object.pk)
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        formset = self.get_formset(data=self.request.POST, instance=self.object)
        if formset.is_valid():
            self.object = form.save()
            formset.instance = self.object
            formset.save()
            messages.success(self.request, f"La venta {self.object.folio} se actualizó.")
            return redirect("sales:detail", pk=self.object.pk)
        return self.render_to_response(self.get_context_data(form=form, formset=formset))


class VentaConfirmView(VentasRequiredMixin, SingleObjectMixin, View):
    model = Venta

    def post(self, request, *args, **kwargs):
        venta = self.get_object()
        try:
            confirmar_venta(venta, usuario=request.user)
        except ValidationError as exc:
            messages.error(request, " ".join(exc.messages))
        else:
            messages.success(request, f"La venta {venta.folio} se confirmó correctamente.")
        return redirect("sales:detail", pk=venta.pk)


class VentaCancelView(VentasRequiredMixin, SingleObjectMixin, View):
    model = Venta

    def post(self, request, *args, **kwargs):
        venta = self.get_object()
        try:
            cancelar_venta(venta, usuario=request.user)
        except ValidationError as exc:
            messages.error(request, " ".join(exc.messages))
        else:
            messages.success(request, f"La venta {venta.folio} se canceló.")
        return redirect("sales:detail", pk=venta.pk)


class PagoCreateView(VentasRequiredMixin, CreateView):
    model = Pago
    form_class = PagoForm
    template_name = "sales/pago_form.html"

    def dispatch(self, request, *args, **kwargs):
        self.venta = get_object_or_404(Venta, pk=kwargs["pk"])
        if self.venta.estado != Venta.Estado.BORRADOR:
            messages.error(request, "Solo se pueden registrar pagos en ventas en borrador.")
            return redirect("sales:detail", pk=self.venta.pk)
        if self.venta.saldo_pendiente <= 0:
            messages.info(request, "La venta ya está pagada por completo.")
            return redirect("sales:detail", pk=self.venta.pk)
        return super().dispatch(request, *args, **kwargs)

    def get_initial(self):
        initial = super().get_initial()
        initial["monto"] = self.venta.saldo_pendiente
        return initial

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["venta"] = self.venta
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["venta"] = self.venta
        context["saldo"] = self.venta.saldo_pendiente
        return context

    def form_valid(self, form):
        form.instance.venta = self.venta
        response = super().form_valid(form)
        messages.success(self.request, f"Pago de ${form.instance.monto:.2f} registrado.")
        return response

    def get_success_url(self):
        return reverse("sales:detail", kwargs={"pk": self.venta.pk})
