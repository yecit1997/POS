from decimal import ROUND_HALF_UP, Decimal

from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Sum
from django.utils.translation import gettext_lazy as _

from apps.customers.models import Cliente
from apps.organization.models import Sucursal
from apps.product.models import Producto


def _money(value):
    return Decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


class Venta(models.Model):
    """A sale ticket. Totals are derived from its line items."""

    class Estado(models.TextChoices):
        BORRADOR = "borrador", _("Borrador")
        PAGADA = "pagada", _("Pagada")
        CANCELADA = "cancelada", _("Cancelada")
        DEVUELTA = "devuelta", _("Devuelta")

    folio = models.CharField(
        max_length=30,
        unique=True,
        blank=True,
        editable=False,
        verbose_name=_("folio"),
    )
    sucursal = models.ForeignKey(
        Sucursal,
        on_delete=models.PROTECT,
        related_name="ventas",
        verbose_name=_("sucursal"),
    )
    cliente = models.ForeignKey(
        Cliente,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="ventas",
        verbose_name=_("cliente"),
    )
    usuario = models.ForeignKey(
        "users.Usuario",
        on_delete=models.PROTECT,
        related_name="ventas_realizadas",
        verbose_name=_("vendedor"),
    )
    estado = models.CharField(
        max_length=20,
        choices=Estado.choices,
        default=Estado.BORRADOR,
        verbose_name=_("estado"),
    )
    subtotal = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0"),
        editable=False,
        verbose_name=_("subtotal"),
    )
    impuestos = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0"),
        editable=False,
        verbose_name=_("impuestos"),
    )
    total = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0"),
        editable=False,
        verbose_name=_("total"),
    )
    notas = models.TextField(blank=True, verbose_name=_("notas"))
    creada_en = models.DateTimeField(auto_now_add=True, verbose_name=_("creada en"))
    actualizado_en = models.DateTimeField(auto_now=True, verbose_name=_("actualizado en"))

    class Meta:
        verbose_name = _("venta")
        verbose_name_plural = _("ventas")
        ordering = ["-creada_en", "-id"]
        indexes = [
            models.Index(fields=["sucursal", "-creada_en"], name="venta_suc_fecha_idx"),
            models.Index(fields=["estado"], name="venta_estado_idx"),
            models.Index(fields=["cliente"], name="venta_cliente_idx"),
        ]

    def __str__(self):
        return self.folio or f"Venta {self.pk}"

    def save(self, *args, **kwargs):
        if not self.folio:
            super().save(*args, **kwargs)
            self.folio = f"V-{self.sucursal.codigo}-{self.pk:08d}"
            super().save(update_fields=["folio"])
            return
        super().save(*args, **kwargs)

    def recalcular_totales(self, guardar=True):
        """Recompute totals from line items (which already include tax)."""
        totales = self.detalles.aggregate(
            subtotal=Sum("subtotal"),
            impuestos=Sum("impuesto"),
            total=Sum("total"),
        )
        self.subtotal = totales["subtotal"] or Decimal("0")
        self.impuestos = totales["impuestos"] or Decimal("0")
        self.total = totales["total"] or Decimal("0")

        if guardar and self.pk:
            self.save(
                update_fields=[
                    "subtotal",
                    "impuestos",
                    "total",
                    "actualizado_en",
                ]
            )
        return self.total

    @property
    def total_pagado(self):
        return self.pagos.aggregate(total=Sum("monto"))["total"] or Decimal("0")

    @property
    def saldo_pendiente(self):
        return _money(self.total - self.total_pagado)

    @property
    def esta_pagada(self):
        return self.total > 0 and self.saldo_pendiente <= Decimal("0")


class DetalleVenta(models.Model):
    """One product line in a sale.

    Prices and tax rates are snapshotted so historical tickets do not change
    when the product catalog is updated later.
    """

    venta = models.ForeignKey(
        Venta,
        on_delete=models.CASCADE,
        related_name="detalles",
        verbose_name=_("venta"),
    )
    producto = models.ForeignKey(
        Producto,
        on_delete=models.PROTECT,
        related_name="detalles_venta",
        verbose_name=_("producto"),
    )
    descripcion = models.CharField(
        max_length=255,
        blank=True,
        verbose_name=_("descripción"),
    )
    cantidad = models.DecimalField(
        max_digits=12,
        decimal_places=3,
        validators=[MinValueValidator(Decimal("0.001"))],
        verbose_name=_("cantidad"),
    )
    precio_unitario = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0"))],
        verbose_name=_("precio unitario"),
    )
    descuento = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0"),
        validators=[MinValueValidator(Decimal("0"))],
        verbose_name=_("descuento"),
    )
    tasa_impuesto = models.DecimalField(
        max_digits=5,
        decimal_places=4,
        null=True,
        blank=True,
        editable=False,
        verbose_name=_("tasa de impuesto"),
    )
    impuesto_incluido = models.BooleanField(
        default=False,
        editable=False,
        verbose_name=_("impuesto incluido"),
    )
    subtotal = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0"),
        editable=False,
        verbose_name=_("subtotal"),
    )
    impuesto = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0"),
        editable=False,
        verbose_name=_("impuesto"),
    )
    total = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0"),
        editable=False,
        verbose_name=_("total"),
    )

    class Meta:
        verbose_name = _("detalle de venta")
        verbose_name_plural = _("detalles de venta")
        ordering = ["id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(cantidad__gt=0),
                name="detalle_venta_cantidad_gt_0",
            ),
            models.CheckConstraint(
                condition=models.Q(precio_unitario__gte=0),
                name="detalle_venta_precio_gte_0",
            ),
            models.CheckConstraint(
                condition=models.Q(descuento__gte=0),
                name="detalle_venta_descuento_gte_0",
            ),
        ]

    def __str__(self):
        return f"{self.cantidad} x {self.descripcion or self.producto}"

    def save(self, *args, **kwargs):
        if self._state.adding:
            if not self.descripcion:
                self.descripcion = self.producto.nombre
            if self.tasa_impuesto is None:
                self.tasa_impuesto = (
                    self.producto.impuesto.tasa if self.producto.impuesto_id else Decimal("0")
                )
            self.impuesto_incluido = bool(
                self.producto.impuesto_id and self.producto.impuesto.incluido_en_precio
            )

        self.calcular()
        update_fields = kwargs.get("update_fields")
        if update_fields is not None:
            kwargs["update_fields"] = set(update_fields) | {"subtotal", "impuesto", "total"}
        super().save(*args, **kwargs)

        if self.venta_id:
            self.venta.recalcular_totales()
        return None

    def delete(self, *args, **kwargs):
        venta = self.venta
        resultado = super().delete(*args, **kwargs)
        if venta.pk:
            venta.recalcular_totales()
        return resultado

    def calcular(self):
        """Compute line totals, handling tax-exclusive and tax-inclusive prices."""
        cantidad = self.cantidad or Decimal("0")
        precio = self.precio_unitario or Decimal("0")
        descuento = self.descuento or Decimal("0")
        tasa = self.tasa_impuesto or Decimal("0")

        bruto = _money(cantidad * precio - descuento)
        if bruto < 0:
            bruto = Decimal("0")

        if self.impuesto_incluido and tasa:
            self.total = bruto
            self.impuesto = _money(bruto - (bruto / (Decimal("1") + tasa)))
            self.subtotal = self.total - self.impuesto
        else:
            self.subtotal = bruto
            self.impuesto = _money(bruto * tasa)
            self.total = self.subtotal + self.impuesto


class Pago(models.Model):
    """Payment applied to a sale. A sale can have several payments."""

    class Metodo(models.TextChoices):
        EFECTIVO = "efectivo", _("Efectivo")
        TARJETA_DEBITO = "tarjeta_debito", _("Tarjeta de débito")
        TARJETA_CREDITO = "tarjeta_credito", _("Tarjeta de crédito")
        TRANSFERENCIA = "transferencia", _("Transferencia")
        VALE = "vale", _("Vale")
        OTRO = "otro", _("Otro")

    venta = models.ForeignKey(
        Venta,
        on_delete=models.CASCADE,
        related_name="pagos",
        verbose_name=_("venta"),
    )
    metodo = models.CharField(
        max_length=20,
        choices=Metodo.choices,
        default=Metodo.EFECTIVO,
        verbose_name=_("método"),
    )
    monto = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
        verbose_name=_("monto"),
    )
    cambio = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0"),
        validators=[MinValueValidator(Decimal("0"))],
        verbose_name=_("cambio"),
        help_text=_("Cambio entregado al cliente en pagos en efectivo."),
    )
    referencia = models.CharField(
        max_length=100,
        blank=True,
        verbose_name=_("referencia"),
        help_text=_("Número de autorización, folio de transferencia, etc."),
    )
    creado_en = models.DateTimeField(auto_now_add=True, verbose_name=_("creado en"))

    class Meta:
        verbose_name = _("pago")
        verbose_name_plural = _("pagos")
        ordering = ["creado_en", "id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(monto__gt=0),
                name="pago_monto_gt_0",
            ),
            models.CheckConstraint(
                condition=models.Q(cambio__gte=0),
                name="pago_cambio_gte_0",
            ),
        ]

    def __str__(self):
        return f"{self.get_metodo_display()}: {self.monto}"
