"""End-to-end checks for the POS interface and its business flows."""

from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from apps.cash.models import MovimientoCaja, SesionCaja
from apps.customers.models import Cliente
from apps.inventory.models import Existencia, MovimientoInventario
from apps.organization.models import Sucursal
from apps.product.models import Categoria, Impuesto, Producto, UnidadMedida
from apps.purchases.models import Compra, DetalleCompra, Proveedor
from apps.sales.models import DetalleVenta, Pago, Venta
from apps.users.models import Usuario


class UiBaseTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.sucursal = Sucursal.objects.create(codigo="MAT", nombre="Matriz")
        cls.usuario = Usuario.objects.create_superuser(
            correo="admin@example.com",
            password="AdminPass123",
            nombre="Admin",
            apellido="Root",
            sucursal=cls.sucursal,
        )
        cls.categoria = Categoria.objects.create(nombre="Abarrotes")
        cls.unidad = UnidadMedida.objects.create(nombre="Pieza", abreviatura="pza")
        cls.iva = Impuesto.objects.create(nombre="IVA", tasa=Decimal("0.16"))
        cls.producto = Producto.objects.create(
            sku="P-001",
            nombre="Refresco",
            categoria=cls.categoria,
            unidad_medida=cls.unidad,
            impuesto=cls.iva,
            precio_venta=Decimal("10.00"),
            costo=Decimal("6.00"),
        )
        cls.cliente = Cliente.objects.create(nombre="Ana", apellido="Cliente")
        cls.proveedor = Proveedor.objects.create(nombre="Distribuidora del Norte")


class UiPagesTests(UiBaseTestCase):
    def setUp(self):
        self.client.force_login(self.usuario)
        self.venta = Venta.objects.create(
            sucursal=self.sucursal,
            cliente=self.cliente,
            usuario=self.usuario,
        )
        DetalleVenta.objects.create(
            venta=self.venta,
            producto=self.producto,
            cantidad=Decimal("1"),
            precio_unitario=Decimal("10.00"),
        )
        self.compra = Compra.objects.create(
            proveedor=self.proveedor,
            sucursal=self.sucursal,
            usuario=self.usuario,
        )
        DetalleCompra.objects.create(
            compra=self.compra,
            producto=self.producto,
            cantidad=Decimal("3"),
            costo_unitario=Decimal("6.00"),
        )
        self.sesion = SesionCaja.objects.create(
            sucursal=self.sucursal,
            abierta_por=self.usuario,
            monto_apertura=Decimal("50.00"),
        )

    def test_paginas_publicas_responden(self):
        urls = [
            reverse("home"),
            reverse("organization:list"),
            reverse("organization:create"),
            reverse("product:list"),
            reverse("product:create"),
            reverse("product:detail", args=[self.producto.pk]),
            reverse("product:update", args=[self.producto.pk]),
            reverse("product:categorias"),
            reverse("product:categoria_create"),
            reverse("product:unidades"),
            reverse("product:unidad_create"),
            reverse("product:impuestos"),
            reverse("product:impuesto_create"),
            reverse("inventory:existencias"),
            reverse("inventory:movimientos"),
            reverse("inventory:movimiento_create"),
            reverse("customers:list"),
            reverse("customers:create"),
            reverse("customers:detail", args=[self.cliente.pk]),
            reverse("customers:update", args=[self.cliente.pk]),
            reverse("sales:list"),
            reverse("sales:create"),
            reverse("sales:detail", args=[self.venta.pk]),
            reverse("sales:update", args=[self.venta.pk]),
            reverse("sales:pago_create", args=[self.venta.pk]),
            reverse("purchases:list"),
            reverse("purchases:create"),
            reverse("purchases:detail", args=[self.compra.pk]),
            reverse("purchases:update", args=[self.compra.pk]),
            reverse("purchases:proveedores"),
            reverse("purchases:proveedor_create"),
            reverse("purchases:proveedor_update", args=[self.proveedor.pk]),
            reverse("cash:list"),
            reverse("cash:create"),
            reverse("cash:detail", args=[self.sesion.pk]),
            reverse("cash:close", args=[self.sesion.pk]),
            reverse("cash:movimiento_create", args=[self.sesion.pk]),
        ]

        for url in urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)

    def test_usuario_sin_permisos_no_entra_al_catalogo(self):
        cajero = Usuario.objects.create_user(
            correo="cajero@example.com",
            password="CajeroPass123",
            nombre="Carlos",
            apellido="Caja",
            rol=Usuario.Rol.CAJERO,
            sucursal=self.sucursal,
        )
        self.client.force_login(cajero)

        response = self.client.get(reverse("product:list"))

        self.assertRedirects(response, reverse("home"))


class VentaFlowTests(UiBaseTestCase):
    def setUp(self):
        self.client.force_login(self.usuario)
        self.sesion = SesionCaja.objects.create(
            sucursal=self.sucursal,
            abierta_por=self.usuario,
            monto_apertura=Decimal("0"),
        )
        MovimientoInventario.registrar(
            producto=self.producto,
            sucursal=self.sucursal,
            cantidad=Decimal("10"),
            tipo=MovimientoInventario.Tipo.ENTRADA,
            usuario=self.usuario,
        )

    def test_confirmar_venta_descuenta_stock_y_registra_caja(self):
        venta = Venta.objects.create(sucursal=self.sucursal, usuario=self.usuario)
        DetalleVenta.objects.create(
            venta=venta,
            producto=self.producto,
            cantidad=Decimal("2"),
            precio_unitario=Decimal("10.00"),
        )
        Pago.objects.create(
            venta=venta,
            metodo=Pago.Metodo.EFECTIVO,
            monto=venta.total,
        )

        response = self.client.post(reverse("sales:confirm", args=[venta.pk]))

        self.assertRedirects(response, reverse("sales:detail", args=[venta.pk]))
        venta.refresh_from_db()
        self.assertEqual(venta.estado, Venta.Estado.PAGADA)
        existencia = Existencia.objects.get(producto=self.producto, sucursal=self.sucursal)
        self.assertEqual(existencia.cantidad, Decimal("8.000"))
        self.assertTrue(
            MovimientoCaja.objects.filter(
                sesion_caja=self.sesion,
                tipo=MovimientoCaja.Tipo.VENTA,
                venta=venta,
                monto=venta.total,
            ).exists()
        )

    def test_cancelar_venta_pagada_devuelve_stock(self):
        venta = Venta.objects.create(sucursal=self.sucursal, usuario=self.usuario)
        DetalleVenta.objects.create(
            venta=venta,
            producto=self.producto,
            cantidad=Decimal("1"),
            precio_unitario=Decimal("10.00"),
        )
        Pago.objects.create(
            venta=venta,
            metodo=Pago.Metodo.EFECTIVO,
            monto=venta.total,
        )
        self.client.post(reverse("sales:confirm", args=[venta.pk]))

        response = self.client.post(reverse("sales:cancel", args=[venta.pk]))

        self.assertRedirects(response, reverse("sales:detail", args=[venta.pk]))
        venta.refresh_from_db()
        self.assertEqual(venta.estado, Venta.Estado.CANCELADA)
        existencia = Existencia.objects.get(producto=self.producto, sucursal=self.sucursal)
        self.assertEqual(existencia.cantidad, Decimal("10.000"))

    def test_no_confirma_venta_sin_pagos(self):
        venta = Venta.objects.create(sucursal=self.sucursal, usuario=self.usuario)
        DetalleVenta.objects.create(
            venta=venta,
            producto=self.producto,
            cantidad=Decimal("1"),
            precio_unitario=Decimal("10.00"),
        )

        self.client.post(reverse("sales:confirm", args=[venta.pk]))

        venta.refresh_from_db()
        self.assertEqual(venta.estado, Venta.Estado.BORRADOR)
        existencia = Existencia.objects.get(producto=self.producto, sucursal=self.sucursal)
        self.assertEqual(existencia.cantidad, Decimal("10.000"))

    def test_registrar_pago_desde_formulario(self):
        venta = Venta.objects.create(sucursal=self.sucursal, usuario=self.usuario)
        DetalleVenta.objects.create(
            venta=venta,
            producto=self.producto,
            cantidad=Decimal("1"),
            precio_unitario=Decimal("10.00"),
        )

        response = self.client.post(
            reverse("sales:pago_create", args=[venta.pk]),
            {
                "metodo": Pago.Metodo.EFECTIVO,
                "monto": "11.60",
                "cambio": "0",
                "referencia": "",
            },
        )

        self.assertRedirects(response, reverse("sales:detail", args=[venta.pk]))
        self.assertEqual(venta.total_pagado, Decimal("11.60"))
        self.assertEqual(venta.saldo_pendiente, Decimal("0.00"))

    def test_crear_venta_desde_formulario(self):
        response = self.client.post(
            reverse("sales:create"),
            {
                "sucursal": self.sucursal.pk,
                "cliente": "",
                "notas": "",
                "detalles-TOTAL_FORMS": "1",
                "detalles-INITIAL_FORMS": "0",
                "detalles-MIN_NUM_FORMS": "0",
                "detalles-MAX_NUM_FORMS": "1000",
                "detalles-0-producto": self.producto.pk,
                "detalles-0-cantidad": "2",
                "detalles-0-precio_unitario": "10.00",
                "detalles-0-descuento": "0",
            },
        )

        venta = Venta.objects.get()
        self.assertRedirects(response, reverse("sales:detail", args=[venta.pk]))
        self.assertEqual(venta.detalles.count(), 1)
        self.assertEqual(venta.total, Decimal("23.20"))


class InventoryFlowTests(UiBaseTestCase):
    def setUp(self):
        self.client.force_login(self.usuario)

    def test_registrar_entrada_de_inventario(self):
        response = self.client.post(
            reverse("inventory:movimiento_create"),
            {
                "producto": self.producto.pk,
                "sucursal": self.sucursal.pk,
                "tipo": MovimientoInventario.Tipo.ENTRADA,
                "cantidad": "7",
                "referencia": "AJ-1",
                "motivo": "Carga inicial",
            },
        )

        self.assertRedirects(response, reverse("inventory:movimientos"))
        existencia = Existencia.objects.get(producto=self.producto, sucursal=self.sucursal)
        self.assertEqual(existencia.cantidad, Decimal("7.000"))
        self.assertTrue(
            MovimientoInventario.objects.filter(
                producto=self.producto,
                tipo=MovimientoInventario.Tipo.ENTRADA,
                referencia="AJ-1",
            ).exists()
        )

    def test_registrar_salida_resta_inventario(self):
        MovimientoInventario.registrar(
            producto=self.producto,
            sucursal=self.sucursal,
            cantidad=Decimal("10"),
            tipo=MovimientoInventario.Tipo.ENTRADA,
            usuario=self.usuario,
        )

        self.client.post(
            reverse("inventory:movimiento_create"),
            {
                "producto": self.producto.pk,
                "sucursal": self.sucursal.pk,
                "tipo": MovimientoInventario.Tipo.SALIDA,
                "cantidad": "3",
                "referencia": "",
                "motivo": "",
            },
        )

        existencia = Existencia.objects.get(producto=self.producto, sucursal=self.sucursal)
        self.assertEqual(existencia.cantidad, Decimal("7.000"))


class CompraFlowTests(UiBaseTestCase):
    def setUp(self):
        self.client.force_login(self.usuario)

    def test_recibir_compra_suma_stock(self):
        compra = Compra.objects.create(
            proveedor=self.proveedor,
            sucursal=self.sucursal,
            usuario=self.usuario,
        )
        DetalleCompra.objects.create(
            compra=compra,
            producto=self.producto,
            cantidad=Decimal("8"),
            costo_unitario=Decimal("6.00"),
        )

        response = self.client.post(reverse("purchases:receive", args=[compra.pk]))

        self.assertRedirects(response, reverse("purchases:detail", args=[compra.pk]))
        compra.refresh_from_db()
        self.assertEqual(compra.estado, Compra.Estado.RECIBIDA)
        existencia = Existencia.objects.get(producto=self.producto, sucursal=self.sucursal)
        self.assertEqual(existencia.cantidad, Decimal("8.000"))
        self.assertTrue(
            MovimientoInventario.objects.filter(
                producto=self.producto,
                tipo=MovimientoInventario.Tipo.COMPRA,
                referencia=compra.folio,
            ).exists()
        )

    def test_crear_compra_desde_formulario(self):
        response = self.client.post(
            reverse("purchases:create"),
            {
                "proveedor": self.proveedor.pk,
                "sucursal": self.sucursal.pk,
                "notas": "",
                "detalles-TOTAL_FORMS": "1",
                "detalles-INITIAL_FORMS": "0",
                "detalles-MIN_NUM_FORMS": "0",
                "detalles-MAX_NUM_FORMS": "1000",
                "detalles-0-producto": self.producto.pk,
                "detalles-0-cantidad": "5",
                "detalles-0-costo_unitario": "6.00",
            },
        )

        compra = Compra.objects.get()
        self.assertRedirects(response, reverse("purchases:detail", args=[compra.pk]))
        self.assertEqual(compra.detalles.count(), 1)
        self.assertEqual(compra.total, Decimal("30.00"))

    def test_cancelar_compra_recibida_devuelve_stock(self):
        compra = Compra.objects.create(
            proveedor=self.proveedor,
            sucursal=self.sucursal,
            usuario=self.usuario,
        )
        DetalleCompra.objects.create(
            compra=compra,
            producto=self.producto,
            cantidad=Decimal("4"),
            costo_unitario=Decimal("6.00"),
        )
        self.client.post(reverse("purchases:receive", args=[compra.pk]))

        response = self.client.post(reverse("purchases:cancel", args=[compra.pk]))

        self.assertRedirects(response, reverse("purchases:detail", args=[compra.pk]))
        compra.refresh_from_db()
        self.assertEqual(compra.estado, Compra.Estado.CANCELADA)
        existencia = Existencia.objects.get(producto=self.producto, sucursal=self.sucursal)
        self.assertEqual(existencia.cantidad, Decimal("0.000"))


class CajaFlowTests(UiBaseTestCase):
    def setUp(self):
        self.client.force_login(self.usuario)

    def test_abrir_mover_y_cerrar_caja(self):
        response = self.client.post(
            reverse("cash:create"),
            {
                "sucursal": self.sucursal.pk,
                "monto_apertura": "50.00",
                "notas": "",
            },
        )

        sesion = SesionCaja.objects.get(sucursal=self.sucursal)
        self.assertRedirects(response, reverse("cash:list"))
        self.assertEqual(sesion.estado, SesionCaja.Estado.ABIERTA)
        self.assertEqual(sesion.abierta_por, self.usuario)

        self.client.post(
            reverse("cash:movimiento_create", args=[sesion.pk]),
            {"tipo": MovimientoCaja.Tipo.INGRESO, "monto": "100.00", "descripcion": "Fondo"},
        )
        sesion.refresh_from_db()
        self.assertEqual(sesion.saldo_sistema, Decimal("150.00"))

        response = self.client.post(
            reverse("cash:close", args=[sesion.pk]),
            {"monto_contado": "145.00", "notas": "Faltante"},
        )

        self.assertRedirects(response, reverse("cash:detail", args=[sesion.pk]))
        sesion.refresh_from_db()
        self.assertEqual(sesion.estado, SesionCaja.Estado.CERRADA)
        self.assertEqual(sesion.monto_cierre_sistema, Decimal("150.00"))
        self.assertEqual(sesion.diferencia, Decimal("-5.00"))

    def test_no_permite_dos_cajas_abiertas_en_la_misma_sucursal(self):
        SesionCaja.objects.create(
            sucursal=self.sucursal,
            abierta_por=self.usuario,
            monto_apertura=Decimal("0"),
        )

        response = self.client.post(
            reverse("cash:create"),
            {"sucursal": self.sucursal.pk, "monto_apertura": "10.00", "notas": ""},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            SesionCaja.objects.filter(
                sucursal=self.sucursal, estado=SesionCaja.Estado.ABIERTA
            ).count(),
            1,
        )
