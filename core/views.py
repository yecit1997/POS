"""Project-level views."""

from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import F, Sum
from django.utils import timezone
from django.views.generic import TemplateView

from apps.cash.models import SesionCaja
from apps.customers.models import Cliente
from apps.inventory.models import Existencia
from apps.product.models import Producto
from apps.sales.models import Venta


class DashboardView(LoginRequiredMixin, TemplateView):
    """Landing page with the numbers a small store needs every day."""

    template_name = "dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        sucursal = user.sucursal
        hoy = timezone.localdate()

        ventas = Venta.objects.all()
        if sucursal:
            ventas = ventas.filter(sucursal=sucursal)

        ventas_hoy = ventas.filter(creada_en__date=hoy)
        context["ventas_hoy_cantidad"] = ventas_hoy.count()
        context["ventas_hoy_total"] = ventas_hoy.aggregate(total=Sum("total"))["total"] or 0

        existencias = Existencia.objects.select_related("producto", "sucursal").filter(
            producto__controlar_stock=True,
            producto__activo=True,
            cantidad__lte=F("producto__stock_minimo"),
        )
        if sucursal:
            existencias = existencias.filter(sucursal=sucursal)
        context["existencias_bajas"] = existencias.order_by("cantidad")[:8]

        context["productos_activos"] = Producto.objects.filter(activo=True).count()
        context["clientes_activos"] = Cliente.objects.filter(activo=True).count()
        context["ventas_recientes"] = ventas.select_related("cliente", "usuario", "sucursal")[:8]

        if sucursal:
            context["sesion_caja"] = (
                SesionCaja.objects.filter(
                    sucursal=sucursal,
                    estado=SesionCaja.Estado.ABIERTA,
                )
                .select_related("abierta_por")
                .first()
            )
        else:
            context["sesion_caja"] = None

        return context
