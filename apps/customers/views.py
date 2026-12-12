from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import Q
from django.urls import reverse_lazy
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from core.permissions import ClientesRequiredMixin

from .forms import ClienteForm
from .models import Cliente


class ClienteListView(ClientesRequiredMixin, ListView):
    model = Cliente
    template_name = "customers/cliente_list.html"
    context_object_name = "clientes"
    paginate_by = 20

    def get_queryset(self):
        queryset = super().get_queryset()
        q = self.request.GET.get("q", "").strip()
        estado = self.request.GET.get("estado", "").strip()

        if q:
            queryset = queryset.filter(
                Q(nombre__icontains=q)
                | Q(apellido__icontains=q)
                | Q(documento_identidad__icontains=q)
                | Q(telefono__icontains=q)
                | Q(correo__icontains=q)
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


class ClienteDetailView(ClientesRequiredMixin, DetailView):
    model = Cliente
    template_name = "customers/cliente_detail.html"
    context_object_name = "cliente"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["ventas"] = self.object.ventas.select_related("sucursal", "usuario")[:10]
        return context


class ClienteCreateView(
    ClientesRequiredMixin,
    SuccessMessageMixin,
    CreateView,
):
    model = Cliente
    form_class = ClienteForm
    template_name = "customers/cliente_form.html"
    success_url = reverse_lazy("customers:list")
    success_message = "El cliente %(nombre_completo)s se creó correctamente."


class ClienteUpdateView(
    ClientesRequiredMixin,
    SuccessMessageMixin,
    UpdateView,
):
    model = Cliente
    form_class = ClienteForm
    template_name = "customers/cliente_form.html"
    success_url = reverse_lazy("customers:list")
    success_message = "El cliente %(nombre_completo)s se actualizó correctamente."
