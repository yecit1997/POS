from decimal import ROUND_HALF_UP, Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Sum
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.organization.models import Sucursal


def _money(value):
    return Decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


class SesionCaja(models.Model):
    """Cash register session (shift) for a branch."""

    class Estado(models.TextChoices):
        ABIERTA = "abierta", _("Abierta")
        CERRADA = "cerrada", _("Cerrada")

    sucursal = models.ForeignKey(
        Sucursal,
        on_delete=models.PROTECT,
        related_name="sesiones_caja",
        verbose_name=_("sucursal"),
    )
    abierta_por = models.ForeignKey(
        "users.Usuario",
        on_delete=models.PROTECT,
        related_name="sesiones_caja_abiertas",
        verbose_name=_("abierta por"),
    )
    cerrada_por = models.ForeignKey(
        "users.Usuario",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="sesiones_caja_cerradas",
        verbose_name=_("cerrada por"),
    )
    estado = models.CharField(
        max_length=20,
        choices=Estado.choices,
        default=Estado.ABIERTA,
        verbose_name=_("estado"),
    )
    monto_apertura = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0"),
        validators=[MinValueValidator(Decimal("0"))],
        verbose_name=_("monto de apertura"),
    )
    monto_cierre_contado = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("0"))],
        verbose_name=_("monto contado al cierre"),
    )
    monto_cierre_sistema = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        editable=False,
        verbose_name=_("monto según sistema"),
    )
    diferencia = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        editable=False,
        verbose_name=_("diferencia"),
    )
    notas = models.TextField(blank=True, verbose_name=_("notas"))
    abierta_en = models.DateTimeField(default=timezone.now, verbose_name=_("abierta en"))
    cerrada_en = models.DateTimeField(null=True, blank=True, verbose_name=_("cerrada en"))

    class Meta:
        verbose_name = _("sesión de caja")
        verbose_name_plural = _("sesiones de caja")
        ordering = ["-abierta_en", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["sucursal"],
                condition=models.Q(estado="abierta"),
                name="sesion_caja_abierta_por_sucursal",
            ),
        ]
        indexes = [
            models.Index(fields=["sucursal", "-abierta_en"], name="caja_suc_fecha_idx"),
        ]

    def __str__(self):
        return f"Caja {self.sucursal} - {self.abierta_en:%Y-%m-%d %H:%M}"

    @property
    def esta_abierta(self):
        return self.estado == self.Estado.ABIERTA

    @property
    def total_movimientos(self):
        return self.movimientos.aggregate(total=Sum("monto"))["total"] or Decimal("0")

    @property
    def saldo_sistema(self):
        return _money(self.monto_apertura + self.total_movimientos)

    def cerrar(self, *, monto_contado, usuario=None, notas=""):
        """Close the session and calculate the cash difference."""
        if not self.esta_abierta:
            raise ValidationError(_("La sesión de caja ya está cerrada."))

        monto_contado = Decimal(monto_contado)
        if monto_contado < 0:
            raise ValidationError(_("El monto contado no puede ser negativo."))

        self.monto_cierre_sistema = self.saldo_sistema
        self.monto_cierre_contado = monto_contado
        self.diferencia = _money(monto_contado - self.monto_cierre_sistema)
        self.cerrada_por = usuario
        self.cerrada_en = timezone.now()
        self.estado = self.Estado.CERRADA
        if notas:
            self.notas = f"{self.notas}\n{notas}".strip()
        self.save(
            update_fields=[
                "monto_cierre_sistema",
                "monto_cierre_contado",
                "diferencia",
                "cerrada_por",
                "cerrada_en",
                "estado",
                "notas",
            ]
        )
        return self.diferencia


class MovimientoCaja(models.Model):
    """Cash movement. ``monto`` is signed: negative values leave the register."""

    class Tipo(models.TextChoices):
        VENTA = "venta", _("Venta")
        INGRESO = "ingreso", _("Ingreso")
        RETIRO = "retiro", _("Retiro")
        GASTO = "gasto", _("Gasto")
        DEVOLUCION = "devolucion", _("Devolución")

    sesion_caja = models.ForeignKey(
        SesionCaja,
        on_delete=models.PROTECT,
        related_name="movimientos",
        verbose_name=_("sesión de caja"),
    )
    tipo = models.CharField(max_length=20, choices=Tipo.choices, verbose_name=_("tipo"))
    monto = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name=_("monto"),
        help_text=_("Positivo para entradas, negativo para salidas."),
    )
    venta = models.ForeignKey(
        "sales.Venta",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="movimientos_caja",
        verbose_name=_("venta"),
    )
    descripcion = models.CharField(max_length=255, blank=True, verbose_name=_("descripción"))
    usuario = models.ForeignKey(
        "users.Usuario",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="movimientos_caja",
        verbose_name=_("usuario"),
    )
    creado_en = models.DateTimeField(auto_now_add=True, verbose_name=_("creado en"))

    class Meta:
        verbose_name = _("movimiento de caja")
        verbose_name_plural = _("movimientos de caja")
        ordering = ["-creado_en", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=~models.Q(monto=0),
                name="mov_caja_monto_no_cero",
            ),
        ]

    def __str__(self):
        return f"{self.get_tipo_display()} {self.monto}"
