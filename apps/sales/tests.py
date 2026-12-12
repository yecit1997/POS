from decimal import Decimal

from django.test import TestCase

from apps.organization.models import Sucursal
from apps.product.models import Categoria, Impuesto, Producto, UnidadMedida
from apps.users.models import Usuario

from .models import DetalleVenta, Pago, Venta


class VentaModelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.usuario = Usuario.objects.create_user(
            correo="cajero@example.com",
            password="CajeroPass123",
            nombre="Carlos",
            apellido="Caja",
        )
        cls.sucursal = Sucursal.objects.create(codigo="MAT", nombre="Matriz")
        categoria = Categoria.objects.create(nombre="Abarrotes")
        unidad = UnidadMedida.objects.create(nombre="Pieza", abreviatura="pza")
        cls.iva = Impuesto.objects.create(nombre="IVA", tasa=Decimal("0.16"))
        cls.producto = Producto.objects.create(
            sku="P-001",
            nombre="Refresco",
            categoria=categoria,
            unidad_medida=unidad,
            impuesto=cls.iva,
            precio_venta=Decimal("10.00"),
            costo=Decimal("6.00"),
        )

    def crear_venta(self):
        return Venta.objects.create(sucursal=self.sucursal, usuario=self.usuario)

    def test_folio_se_genera_al_guardar(self):
        venta = self.crear_venta()

        self.assertRegex(venta.folio, r"^V-MAT-\d{8}$")

    def test_detalle_calcula_impuesto_agregado(self):
        venta = self.crear_venta()

        detalle = DetalleVenta.objects.create(
            venta=venta,
            producto=self.producto,
            cantidad=Decimal("2"),
            precio_unitario=Decimal("10.00"),
        )

        self.assertEqual(detalle.subtotal, Decimal("20.00"))
        self.assertEqual(detalle.impuesto, Decimal("3.20"))
        self.assertEqual(detalle.total, Decimal("23.20"))

        venta.refresh_from_db()
        self.assertEqual(venta.subtotal, Decimal("20.00"))
        self.assertEqual(venta.impuestos, Decimal("3.20"))
        self.assertEqual(venta.total, Decimal("23.20"))

    def test_detalle_calcula_impuesto_incluido(self):
        impuesto_incluido = Impuesto.objects.create(
            nombre="IVA incluido",
            tasa=Decimal("0.16"),
            incluido_en_precio=True,
        )
        producto = Producto.objects.create(
            sku="P-002",
            nombre="Producto con IVA incluido",
            categoria=self.producto.categoria,
            unidad_medida=self.producto.unidad_medida,
            impuesto=impuesto_incluido,
            precio_venta=Decimal("11.60"),
        )
        venta = self.crear_venta()

        detalle = DetalleVenta.objects.create(
            venta=venta,
            producto=producto,
            cantidad=Decimal("1"),
            precio_unitario=Decimal("11.60"),
        )

        self.assertEqual(detalle.subtotal, Decimal("10.00"))
        self.assertEqual(detalle.impuesto, Decimal("1.60"))
        self.assertEqual(detalle.total, Decimal("11.60"))

    def test_descuento_por_linea(self):
        venta = self.crear_venta()

        detalle = DetalleVenta.objects.create(
            venta=venta,
            producto=self.producto,
            cantidad=Decimal("2"),
            precio_unitario=Decimal("10.00"),
            descuento=Decimal("5.00"),
        )

        self.assertEqual(detalle.subtotal, Decimal("15.00"))
        self.assertEqual(detalle.impuesto, Decimal("2.40"))
        self.assertEqual(detalle.total, Decimal("17.40"))

    def test_pagos_y_saldo(self):
        venta = self.crear_venta()
        DetalleVenta.objects.create(
            venta=venta,
            producto=self.producto,
            cantidad=Decimal("2"),
            precio_unitario=Decimal("10.00"),
        )
        Pago.objects.create(
            venta=venta,
            metodo=Pago.Metodo.EFECTIVO,
            monto=Decimal("20.00"),
        )

        self.assertEqual(venta.total_pagado, Decimal("20.00"))
        self.assertEqual(venta.saldo_pendiente, Decimal("3.20"))
        self.assertFalse(venta.esta_pagada)

        Pago.objects.create(
            venta=venta,
            metodo=Pago.Metodo.TARJETA_DEBITO,
            monto=Decimal("3.20"),
        )
        self.assertEqual(venta.saldo_pendiente, Decimal("0.00"))
        self.assertTrue(venta.esta_pagada)
