from decimal import Decimal

from django.test import TestCase

from apps.organization.models import Sucursal
from apps.product.models import Categoria, Producto, UnidadMedida
from apps.users.models import Usuario

from .models import Compra, DetalleCompra, Proveedor


class CompraModelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.usuario = Usuario.objects.create_user(
            correo="almacen@example.com",
            password="AlmacenPass123",
            nombre="Alma",
            apellido="Almacén",
        )
        cls.sucursal = Sucursal.objects.create(codigo="MAT", nombre="Matriz")
        cls.proveedor = Proveedor.objects.create(nombre="Distribuidora del Norte")
        categoria = Categoria.objects.create(nombre="Abarrotes")
        unidad = UnidadMedida.objects.create(nombre="Pieza", abreviatura="pza")
        cls.producto = Producto.objects.create(
            sku="P-001",
            nombre="Refresco",
            categoria=categoria,
            unidad_medida=unidad,
            precio_venta=Decimal("10.00"),
        )

    def test_totales_de_compra(self):
        compra = Compra.objects.create(
            proveedor=self.proveedor,
            sucursal=self.sucursal,
            usuario=self.usuario,
        )

        detalle = DetalleCompra.objects.create(
            compra=compra,
            producto=self.producto,
            cantidad=Decimal("12"),
            costo_unitario=Decimal("6.50"),
        )

        self.assertEqual(detalle.subtotal, Decimal("78.00"))
        compra.refresh_from_db()
        self.assertEqual(compra.subtotal, Decimal("78.00"))
        self.assertEqual(compra.total, Decimal("78.00"))
        self.assertRegex(compra.folio, r"^C-\d{8}$")
