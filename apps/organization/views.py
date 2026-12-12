from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import Q
from django.urls import reverse_lazy
from django.views.generic import CreateView, ListView, UpdateView

from core.permissions import AdministracionRequiredMixin

from .forms import SucursalForm
from .models import Sucursal


class SucursalListView(AdministracionRequiredMixin, ListView):
    model = Sucursal
    template_name = "organization/sucursal_list.html"
    context_object_name = "sucursales"
    paginate_by = 15

    def get_queryset(self):
        queryset = super().get_queryset()
        q = self.request.GET.get("q", "").strip()
        activa = self.request.GET.get("activa", "").strip()

        if q:
            queryset = queryset.filter(
                Q(codigo__icontains=q)
                | Q(nombre__icontains=q)
                | Q(encargado__icontains=q)
                | Q(telefono__icontains=q)
            )
        if activa in {"0", "1"}:
            queryset = queryset.filter(activa=activa == "1")
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["filtros"] = {
            "q": self.request.GET.get("q", ""),
            "activa": self.request.GET.get("activa", ""),
        }
        return context


class SucursalFormContextMixin:
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["submit_label"] = (
            "Guardar cambios" if getattr(self, "object", None) else "Crear sucursal"
        )
        return context


class SucursalCreateView(
    AdministracionRequiredMixin,
    SucursalFormContextMixin,
    SuccessMessageMixin,
    CreateView,
):
    model = Sucursal
    form_class = SucursalForm
    template_name = "organization/sucursal_form.html"
    success_url = reverse_lazy("organization:list")
    success_message = "La sucursal %(nombre)s se creó correctamente."


class SucursalUpdateView(
    AdministracionRequiredMixin,
    SucursalFormContextMixin,
    SuccessMessageMixin,
    UpdateView,
):
    model = Sucursal
    form_class = SucursalForm
    template_name = "organization/sucursal_form.html"
    success_url = reverse_lazy("organization:list")
    success_message = "La sucursal %(nombre)s se actualizó correctamente."
