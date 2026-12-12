from decimal import Decimal

from django.db import IntegrityError, transaction
from django.test import TestCase

from apps.organization.models import Sucursal
from apps.users.models import Usuario

from .models import MovimientoCaja, SesionCaja


class CajaModelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.usuario = Usuario.objects.create_user(
            correo="cajero@example.com",
            password="CajeroPass123",
            nombre="Carlos",
            apellido="Caja",
        )
        cls.sucursal = Sucursal.objects.create(codigo="MAT", nombre="Matriz")

    def test_cierre_calcula_diferencia(self):
        sesion = SesionCaja.objects.create(
            sucursal=self.sucursal,
            abierta_por=self.usuario,
            monto_apertura=Decimal("50.00"),
        )
        MovimientoCaja.objects.create(
            sesion_caja=sesion,
            tipo=MovimientoCaja.Tipo.VENTA,
            monto=Decimal("100.00"),
            usuario=self.usuario,
        )

        self.assertEqual(sesion.saldo_sistema, Decimal("150.00"))

        diferencia = sesion.cerrar(monto_contado=Decimal("145.00"), usuario=self.usuario)

        self.assertEqual(diferencia, Decimal("-5.00"))
        sesion.refresh_from_db()
        self.assertEqual(sesion.estado, SesionCaja.Estado.CERRADA)
        self.assertEqual(sesion.monto_cierre_sistema, Decimal("150.00"))
        self.assertEqual(sesion.monto_cierre_contado, Decimal("145.00"))
        self.assertEqual(sesion.diferencia, Decimal("-5.00"))
        self.assertEqual(sesion.cerrada_por, self.usuario)

    def test_solo_una_sesion_abierta_por_sucursal(self):
        SesionCaja.objects.create(
            sucursal=self.sucursal,
            abierta_por=self.usuario,
            monto_apertura=Decimal("0"),
        )

        with self.assertRaises(IntegrityError), transaction.atomic():
            SesionCaja.objects.create(
                sucursal=self.sucursal,
                abierta_por=self.usuario,
                monto_apertura=Decimal("0"),
            )
