from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase

from apps.organization.models import Sucursal
from apps.product.models import Categoria, Producto, UnidadMedida

from .models import Existencia, MovimientoInventario


class InventarioModelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.sucursal = Sucursal.objects.create(codigo="MAT", nombre="Matriz")
        categoria = Categoria.objects.create(nombre="Abarrotes")
        unidad = UnidadMedida.objects.create(nombre="Pieza", abreviatura="pza")
        cls.producto = Producto.objects.create(
            sku="P-001",
            nombre="Refresco",
            categoria=categoria,
            unidad_medida=unidad,
            precio_venta=Decimal("10.00"),
            stock_minimo=Decimal("5.00"),
        )

    def test_registrar_movimiento_actualiza_existencia(self):
        movimiento = MovimientoInventario.registrar(
            producto=self.producto,
            sucursal=self.sucursal,
            cantidad=Decimal("10.000"),
            tipo=MovimientoInventario.Tipo.ENTRADA,
        )

        existencia = Existencia.objects.get(producto=self.producto, sucursal=self.sucursal)
        self.assertEqual(existencia.cantidad, Decimal("10.000"))
        self.assertEqual(movimiento.existencia_resultante, Decimal("10.000"))
        self.assertFalse(existencia.bajo_minimo)

    def test_salida_descuenta_existencia(self):
        MovimientoInventario.registrar(
            producto=self.producto,
            sucursal=self.sucursal,
            cantidad=Decimal("10.000"),
            tipo=MovimientoInventario.Tipo.ENTRADA,
        )

        movimiento = MovimientoInventario.registrar(
            producto=self.producto,
            sucursal=self.sucursal,
            cantidad=Decimal("-3.000"),
            tipo=MovimientoInventario.Tipo.SALIDA,
        )

        existencia = Existencia.objects.get(producto=self.producto, sucursal=self.sucursal)
        self.assertEqual(existencia.cantidad, Decimal("7.000"))
        self.assertEqual(movimiento.existencia_resultante, Decimal("7.000"))

    def test_movimiento_no_se_puede_modificar(self):
        movimiento = MovimientoInventario.registrar(
            producto=self.producto,
            sucursal=self.sucursal,
            cantidad=Decimal("1.000"),
            tipo=MovimientoInventario.Tipo.ENTRADA,
        )

        movimiento.cantidad = Decimal("2.000")
        with self.assertRaises(ValidationError):
            movimiento.save()
