from django.test import TestCase

from .models import Cliente


class ClienteModelTests(TestCase):
    def test_nombre_completo_y_documento(self):
        cliente = Cliente.objects.create(
            nombre="Ana",
            apellido="López",
            documento_identidad=" 12345 ",
        )

        self.assertEqual(cliente.nombre_completo, "Ana López")
        self.assertEqual(cliente.documento_identidad, "12345")
        self.assertEqual(str(cliente), "Ana López")
