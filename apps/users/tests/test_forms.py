from django.test import TestCase

from apps.users.forms import (
    UsuarioAuthenticationForm,
    UsuarioBajaForm,
    UsuarioCreationForm,
    UsuarioPasswordResetForm,
    UsuarioUpdateForm,
)
from apps.users.models import Usuario


class UsuarioFormTests(TestCase):
    def crear_usuario(self, **overrides):
        data = {
            "correo": "ana@example.com",
            "password": "ClaveSegura123",
            "nombre": "Ana",
            "apellido": "Pérez",
        }
        data.update(overrides)
        return Usuario.objects.create_user(**data)

    def test_formulario_de_login_usa_correo(self):
        form = UsuarioAuthenticationForm()

        self.assertEqual(form.fields["username"].label, "Correo electrónico")
        self.assertEqual(form.fields["username"].widget.input_type, "email")

    def test_formulario_de_creacion_valido(self):
        form = UsuarioCreationForm(
            data={
                "correo": "nuevo@example.com",
                "nombre": "Nuevo",
                "apellido": "Usuario",
                "telefono": "5551234567",
                "direccion": "",
                "rol": Usuario.Rol.CAJERO,
                "estado": Usuario.Estado.ACTIVO,
                "codigo_empleado": "EMP-001",
                "documento_identidad": "",
                "fecha_ingreso": "",
                "sucursal": "Centro",
                "debe_cambiar_password": "",
                "notas": "",
                "password1": "ClaveSegura123",
                "password2": "ClaveSegura123",
            }
        )

        self.assertTrue(form.is_valid(), form.errors)

    def test_correo_duplicado_ignora_mayusculas(self):
        self.crear_usuario(correo="ana@example.com")

        form = UsuarioCreationForm(
            data={
                "correo": "ANA@EXAMPLE.COM",
                "nombre": "Otra",
                "apellido": "Persona",
                "rol": Usuario.Rol.CAJERO,
                "estado": Usuario.Estado.ACTIVO,
                "password1": "ClaveSegura123",
                "password2": "ClaveSegura123",
            }
        )

        self.assertFalse(form.is_valid())
        self.assertIn("correo", form.errors)

    def test_actualizacion_permite_conservar_el_mismo_correo(self):
        usuario = self.crear_usuario()

        form = UsuarioUpdateForm(
            data={
                "correo": usuario.correo,
                "nombre": "Ana María",
                "apellido": usuario.apellido,
                "rol": usuario.rol,
                "estado": usuario.estado,
            },
            instance=usuario,
        )

        self.assertTrue(form.is_valid(), form.errors)

    def test_motivo_de_baja_es_opcional(self):
        form = UsuarioBajaForm(data={})

        self.assertTrue(form.is_valid())

    def test_recuperacion_ignora_usuarios_inactivos(self):
        self.crear_usuario(correo="inactivo@example.com", estado=Usuario.Estado.INACTIVO)
        form = UsuarioPasswordResetForm(data={"email": "inactivo@example.com"})

        self.assertTrue(form.is_valid())
        self.assertEqual(list(form.get_users("inactivo@example.com")), [])
