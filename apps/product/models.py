from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils.translation import gettext_lazy as _

from core.validators import validate_image_size


class Categoria(models.Model):
    """Product category, optionally nested one or more levels deep."""

    nombre = models.CharField(max_length=100, unique=True, verbose_name=_("nombre"))
    descripcion = models.TextField(blank=True, verbose_name=_("descripción"))
    categoria_padre = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="subcategorias",
        verbose_name=_("categoría padre"),
    )
    activa = models.BooleanField(default=True, verbose_name=_("activa"))
    creado_en = models.DateTimeField(auto_now_add=True, verbose_name=_("creado en"))
    actualizado_en = models.DateTimeField(auto_now=True, verbose_name=_("actualizado en"))

    class Meta:
        verbose_name = _("categoría")
        verbose_name_plural = _("categorías")
        ordering = ["nombre", "id"]

    def __str__(self):
        return self.nombre

    def clean(self):
        super().clean()
        if not self.categoria_padre_id or not self.pk:
            return

        # Walk up the tree to reject cycles (A -> B -> A).
        ancestro = self.categoria_padre
        visitados = {self.pk}
        while ancestro is not None:
            if ancestro.pk in visitados:
                raise ValidationError(
                    {"categoria_padre": _("La jerarquía de categorías no puede tener ciclos.")}
                )
            visitados.add(ancestro.pk)
            ancestro = ancestro.categoria_padre


class UnidadMedida(models.Model):
    """Unit used to sell a product (piece, kilogram, liter, ...)."""

    nombre = models.CharField(max_length=50, unique=True, verbose_name=_("nombre"))
    abreviatura = models.CharField(
        max_length=10,
        unique=True,
        verbose_name=_("abreviatura"),
        help_text=_("Por ejemplo: pza, kg, L."),
    )
    activa = models.BooleanField(default=True, verbose_name=_("activa"))

    class Meta:
        verbose_name = _("unidad de medida")
        verbose_name_plural = _("unidades de medida")
        ordering = ["nombre"]

    def __str__(self):
        return f"{self.nombre} ({self.abreviatura})"


class Impuesto(models.Model):
    """Tax rate applied to a product."""

    nombre = models.CharField(max_length=50, unique=True, verbose_name=_("nombre"))
    tasa = models.DecimalField(
        max_digits=5,
        decimal_places=4,
        validators=[MinValueValidator(Decimal("0")), MaxValueValidator(Decimal("1"))],
        verbose_name=_("tasa"),
        help_text=_("Tasa expresada como fracción: 0.1600 equivale a 16 %."),
    )
    incluido_en_precio = models.BooleanField(
        default=False,
        verbose_name=_("incluido en el precio"),
        help_text=_("Si está activo, el precio de venta ya incluye este impuesto."),
    )
    activo = models.BooleanField(default=True, verbose_name=_("activo"))

    class Meta:
        verbose_name = _("impuesto")
        verbose_name_plural = _("impuestos")
        ordering = ["nombre"]

    def __str__(self):
        return f"{self.nombre} ({self.porcentaje} %)"

    @property
    def porcentaje(self):
        return (self.tasa * 100).quantize(Decimal("0.01"))


class Producto(models.Model):
    """Item that can be sold and tracked in inventory."""

    sku = models.CharField(
        max_length=40,
        unique=True,
        verbose_name=_("SKU"),
        help_text=_("Código interno único del producto."),
    )
    codigo_barras = models.CharField(
        max_length=64,
        unique=True,
        null=True,
        blank=True,
        verbose_name=_("código de barras"),
    )
    nombre = models.CharField(max_length=150, verbose_name=_("nombre"))
    descripcion = models.TextField(blank=True, verbose_name=_("descripción"))
    categoria = models.ForeignKey(
        Categoria,
        on_delete=models.PROTECT,
        related_name="productos",
        verbose_name=_("categoría"),
    )
    unidad_medida = models.ForeignKey(
        UnidadMedida,
        on_delete=models.PROTECT,
        related_name="productos",
        verbose_name=_("unidad de medida"),
    )
    impuesto = models.ForeignKey(
        Impuesto,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="productos",
        verbose_name=_("impuesto"),
    )
    precio_venta = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0"))],
        verbose_name=_("precio de venta"),
    )
    costo = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0"),
        validators=[MinValueValidator(Decimal("0"))],
        verbose_name=_("costo"),
    )
    stock_minimo = models.DecimalField(
        max_digits=12,
        decimal_places=3,
        default=Decimal("0"),
        validators=[MinValueValidator(Decimal("0"))],
        verbose_name=_("stock mínimo"),
    )
    controlar_stock = models.BooleanField(
        default=True,
        verbose_name=_("controlar stock"),
        help_text=_("Desactívalo para servicios o productos que no llevan inventario."),
    )
    permite_venta_sin_stock = models.BooleanField(
        default=False,
        verbose_name=_("permitir venta sin stock"),
    )
    activo = models.BooleanField(default=True, verbose_name=_("activo"))
    imagen = models.ImageField(
        upload_to="productos/",
        null=True,
        blank=True,
        validators=[validate_image_size],
        verbose_name=_("imagen"),
    )
    creado_en = models.DateTimeField(auto_now_add=True, verbose_name=_("creado en"))
    actualizado_en = models.DateTimeField(auto_now=True, verbose_name=_("actualizado en"))

    class Meta:
        verbose_name = _("producto")
        verbose_name_plural = _("productos")
        ordering = ["nombre", "id"]
        indexes = [
            models.Index(fields=["nombre"], name="producto_nombre_idx"),
            models.Index(fields=["activo"], name="producto_activo_idx"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(precio_venta__gte=0),
                name="producto_precio_venta_gte_0",
            ),
            models.CheckConstraint(
                condition=models.Q(costo__gte=0),
                name="producto_costo_gte_0",
            ),
            models.CheckConstraint(
                condition=models.Q(stock_minimo__gte=0),
                name="producto_stock_minimo_gte_0",
            ),
        ]

    def __str__(self):
        return f"{self.nombre} ({self.sku})"

    def save(self, *args, **kwargs):
        if self.sku:
            self.sku = self.sku.strip()
        self.codigo_barras = (self.codigo_barras or "").strip() or None
        super().save(*args, **kwargs)

    @property
    def margen_porcentaje(self):
        if not self.precio_venta:
            return Decimal("0")
        return ((self.precio_venta - self.costo) / self.precio_venta * 100).quantize(
            Decimal("0.01")
        )

    @property
    def precio_con_impuesto(self):
        if not self.impuesto:
            return self.precio_venta
        if self.impuesto.incluido_en_precio:
            return self.precio_venta
        return (self.precio_venta * (1 + self.impuesto.tasa)).quantize(Decimal("0.01"))
