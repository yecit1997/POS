from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.utils.translation import gettext_lazy as _

from apps.organization.models import Sucursal
from apps.product.models import Producto


class Existencia(models.Model):
    """Current stock of a product in a given branch."""

    producto = models.ForeignKey(
        Producto,
        on_delete=models.CASCADE,
        related_name="existencias",
        verbose_name=_("producto"),
    )
    sucursal = models.ForeignKey(
        Sucursal,
        on_delete=models.CASCADE,
        related_name="existencias",
        verbose_name=_("sucursal"),
    )
    cantidad = models.DecimalField(
        max_digits=12,
        decimal_places=3,
        default=Decimal("0"),
        verbose_name=_("cantidad"),
    )
    actualizado_en = models.DateTimeField(auto_now=True, verbose_name=_("actualizado en"))

    class Meta:
        verbose_name = _("existencia")
        verbose_name_plural = _("existencias")
        ordering = ["producto__nombre", "sucursal__nombre"]
        constraints = [
            models.UniqueConstraint(
                fields=["producto", "sucursal"],
                name="existencia_producto_sucursal_unica",
            ),
        ]
        indexes = [
            models.Index(fields=["sucursal", "producto"], name="existencia_suc_prod_idx"),
        ]

    def __str__(self):
        return f"{self.producto} en {self.sucursal}: {self.cantidad}"

    @property
    def bajo_minimo(self):
        return self.cantidad <= self.producto.stock_minimo


class MovimientoInventario(models.Model):
    """Immutable ledger entry for every stock change.

    ``cantidad`` is signed: positive values add stock and negative values
    remove it. Use :meth:`registrar` so the related ``Existencia`` row stays in
    sync inside a transaction.
    """

    class Tipo(models.TextChoices):
        ENTRADA = "entrada", _("Entrada")
        SALIDA = "salida", _("Salida")
        AJUSTE = "ajuste", _("Ajuste")
        VENTA = "venta", _("Venta")
        COMPRA = "compra", _("Compra")
        DEVOLUCION = "devolucion", _("Devolución")
        MERMA = "merma", _("Merma")

    producto = models.ForeignKey(
        Producto,
        on_delete=models.PROTECT,
        related_name="movimientos_inventario",
        verbose_name=_("producto"),
    )
    sucursal = models.ForeignKey(
        Sucursal,
        on_delete=models.PROTECT,
        related_name="movimientos_inventario",
        verbose_name=_("sucursal"),
    )
    tipo = models.CharField(max_length=20, choices=Tipo.choices, verbose_name=_("tipo"))
    cantidad = models.DecimalField(
        max_digits=12,
        decimal_places=3,
        verbose_name=_("cantidad"),
        help_text=_("Positiva para entradas, negativa para salidas."),
    )
    existencia_resultante = models.DecimalField(
        max_digits=12,
        decimal_places=3,
        editable=False,
        null=True,
        blank=True,
        verbose_name=_("existencia resultante"),
    )
    referencia = models.CharField(
        max_length=100,
        blank=True,
        verbose_name=_("referencia"),
        help_text=_("Folio de venta, compra u otro documento relacionado."),
    )
    motivo = models.TextField(blank=True, verbose_name=_("motivo"))
    usuario = models.ForeignKey(
        "users.Usuario",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="movimientos_inventario",
        verbose_name=_("usuario"),
    )
    creado_en = models.DateTimeField(auto_now_add=True, verbose_name=_("creado en"))

    class Meta:
        verbose_name = _("movimiento de inventario")
        verbose_name_plural = _("movimientos de inventario")
        ordering = ["-creado_en", "-id"]
        indexes = [
            models.Index(
                fields=["sucursal", "producto", "-creado_en"],
                name="mov_inv_suc_prod_fecha_idx",
            ),
        ]
        constraints = [
            models.CheckConstraint(
                condition=~models.Q(cantidad=0),
                name="mov_inventario_cantidad_no_cero",
            ),
        ]

    def __str__(self):
        return f"{self.get_tipo_display()} {self.cantidad} de {self.producto}"

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValidationError(
                _("Los movimientos de inventario no se pueden modificar; registra un ajuste.")
            )
        cantidad = Decimal(self.cantidad)
        if not cantidad:
            raise ValidationError({"cantidad": _("La cantidad debe ser distinta de cero.")})
        self.cantidad = cantidad

        with transaction.atomic():
            existencia, _creada = Existencia.objects.select_for_update().get_or_create(
                producto=self.producto,
                sucursal=self.sucursal,
                defaults={"cantidad": Decimal("0")},
            )
            existencia.cantidad += self.cantidad
            existencia.save(update_fields=["cantidad", "actualizado_en"])
            self.existencia_resultante = existencia.cantidad
            super().save(*args, **kwargs)

        return None

    @classmethod
    def registrar(
        cls,
        *,
        producto,
        sucursal,
        cantidad,
        tipo,
        usuario=None,
        referencia="",
        motivo="",
    ):
        """Create a movement and update the current stock atomically."""
        return cls.objects.create(
            producto=producto,
            sucursal=sucursal,
            cantidad=cantidad,
            tipo=tipo,
            usuario=usuario,
            referencia=referencia,
            motivo=motivo,
        )
