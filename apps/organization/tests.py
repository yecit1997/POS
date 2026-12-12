from django.test import TestCase

from apps.organization.models import Sucursal


class SucursalModelTests(TestCase):
    def test_codigo_se_normaliza_en_mayusculas(self):
        sucursal = Sucursal.objects.create(codigo="  matriz ", nombre="Matriz")

        self.assertEqual(sucursal.codigo, "MATRIZ")
        self.assertEqual(str(sucursal), "MATRIZ - Matriz")
