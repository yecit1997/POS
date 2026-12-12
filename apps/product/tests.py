from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase

from .models import Categoria, Impuesto, Producto, UnidadMedida


class ProductoModelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.categoria = Categoria.objects.create(nombre="Abarrotes")
        cls.unidad = UnidadMedida.objects.create(nombre="Pieza", abreviatura="pza")

    def test_precio_con_impuesto_agregado(self):
        impuesto = Impuesto.objects.create(nombre="IVA", tasa=Decimal("0.16"))
        producto = Producto.objects.create(
            sku="P-001",
            nombre="Refresco",
            categoria=self.categoria,
            unidad_medida=self.unidad,
            impuesto=impuesto,
            precio_venta=Decimal("10.00"),
            costo=Decimal("6.00"),
        )

        self.assertEqual(producto.precio_con_impuesto, Decimal("11.60"))
        self.assertEqual(producto.margen_porcentaje, Decimal("40.00"))
        self.assertEqual(str(impuesto), "IVA (16.00 %)")

    def test_precio_con_impuesto_incluido_no_se_duplica(self):
        impuesto = Impuesto.objects.create(
            nombre="IVA incluido",
            tasa=Decimal("0.16"),
            incluido_en_precio=True,
        )
        producto = Producto.objects.create(
            sku="P-002",
            nombre="Producto con IVA incluido",
            categoria=self.categoria,
            unidad_medida=self.unidad,
            impuesto=impuesto,
            precio_venta=Decimal("11.60"),
        )

        self.assertEqual(producto.precio_con_impuesto, Decimal("11.60"))

    def test_categoria_no_permite_ciclos(self):
        padre = Categoria.objects.create(nombre="Padre")
        hija = Categoria.objects.create(nombre="Hija", categoria_padre=padre)

        padre.categoria_padre = hija
        with self.assertRaises(ValidationError):
            padre.clean()

    def test_codigo_de_barras_vacio_se_guarda_como_nulo(self):
        producto = Producto.objects.create(
            sku="P-003",
            nombre="Sin código",
            categoria=self.categoria,
            unidad_medida=self.unidad,
            codigo_barras="",
            precio_venta=Decimal("5.00"),
        )

        self.assertIsNone(producto.codigo_barras)
