from django.contrib.auth.tokens import default_token_generator
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from apps.users.models import Usuario


class UsuarioViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = Usuario.objects.create_superuser(
            correo="admin@example.com",
            password="AdminPass123",
            nombre="Admin",
            apellido="Root",
        )
        cls.manager = Usuario.objects.create_user(
            correo="manager@example.com",
            password="ManagerPass123",
            nombre="Marta",
            apellido="Gestión",
            rol=Usuario.Rol.ADMINISTRADOR,
        )
        cls.cajero = Usuario.objects.create_user(
            correo="cajero@example.com",
            password="CajeroPass123",
            nombre="Carlos",
            apellido="Caja",
            rol=Usuario.Rol.CAJERO,
        )

    def datos_usuario(self, **overrides):
        data = {
            "correo": "nuevo@example.com",
            "nombre": "Nuevo",
            "apellido": "Usuario",
            "telefono": "5551234567",
            "direccion": "Calle 1",
            "rol": Usuario.Rol.CAJERO,
            "estado": Usuario.Estado.ACTIVO,
            "codigo_empleado": "EMP-100",
            "documento_identidad": "DOC-100",
            "fecha_ingreso": "2026-01-15",
            "debe_cambiar_password": "",
            "notas": "",
        }
        data.update(overrides)
        return data

    def test_listado_requiere_login(self):
        response = self.client.get(reverse("users:list"))

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("users:login"), response.url)

    def test_cajero_no_puede_gestionar_usuarios(self):
        self.client.force_login(self.cajero)

        response = self.client.get(reverse("users:list"))

        self.assertRedirects(response, reverse("users:perfil"))

    def test_admin_puede_listar_usuarios(self):
        self.client.force_login(self.admin)

        response = self.client.get(reverse("users:list"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "users/usuario_list.html")

    def test_administrador_por_rol_puede_listar_usuarios(self):
        self.client.force_login(self.manager)

        response = self.client.get(reverse("users:list"))

        self.assertEqual(response.status_code, 200)

    def test_admin_puede_ver_detalle(self):
        self.client.force_login(self.admin)

        response = self.client.get(reverse("users:detail", args=[self.cajero.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "users/usuario_detail.html")

    def test_admin_puede_crear_usuario(self):
        self.client.force_login(self.admin)
        data = self.datos_usuario(
            password1="ClaveSegura123",
            password2="ClaveSegura123",
        )

        response = self.client.post(reverse("users:create"), data)

        self.assertRedirects(response, reverse("users:list"))
        usuario = Usuario.objects.get(correo="nuevo@example.com")
        self.assertTrue(usuario.check_password("ClaveSegura123"))

    def test_admin_puede_actualizar_usuario(self):
        self.client.force_login(self.admin)
        data = self.datos_usuario(
            correo=self.cajero.correo,
            nombre="Carlos Alberto",
        )

        response = self.client.post(
            reverse("users:update", args=[self.cajero.pk]),
            data,
        )

        self.assertRedirects(response, reverse("users:list"))
        self.cajero.refresh_from_db()
        self.assertEqual(self.cajero.nombre, "Carlos Alberto")

    def test_admin_no_puede_dar_baja_a_si_mismo(self):
        self.client.force_login(self.admin)

        response = self.client.get(reverse("users:baja", args=[self.admin.pk]))

        self.assertEqual(response.status_code, 404)

    def test_admin_no_puede_desactivarse_desde_el_formulario(self):
        self.client.force_login(self.admin)
        data = self.datos_usuario(
            correo=self.admin.correo,
            estado=Usuario.Estado.INACTIVO,
        )

        response = self.client.post(
            reverse("users:update", args=[self.admin.pk]),
            data,
        )

        self.assertEqual(response.status_code, 200)
        self.admin.refresh_from_db()
        self.assertEqual(self.admin.estado, Usuario.Estado.ACTIVO)

    def test_admin_puede_dar_baja_a_otro_usuario(self):
        self.client.force_login(self.admin)

        response = self.client.post(
            reverse("users:baja", args=[self.cajero.pk]),
            {"motivo": "Fin de contrato"},
        )

        self.assertRedirects(
            response,
            reverse("users:detail", args=[self.cajero.pk]),
        )
        self.cajero.refresh_from_db()
        self.assertEqual(self.cajero.estado, Usuario.Estado.INACTIVO)
        self.assertIsNotNone(self.cajero.fecha_baja)
        self.assertEqual(self.cajero.motivo_baja, "Fin de contrato")
        self.assertFalse(self.cajero.is_active)

    def test_login_de_admin_redirige_al_panel(self):
        response = self.client.post(
            reverse("users:login"),
            {"username": self.admin.correo, "password": "AdminPass123"},
        )

        self.assertRedirects(response, reverse("home"))

    def test_login_de_cajero_redirige_al_panel(self):
        response = self.client.post(
            reverse("users:login"),
            {"username": self.cajero.correo, "password": "CajeroPass123"},
        )

        self.assertRedirects(response, reverse("home"))

    def test_login_con_cambio_pendiente_redirige_a_cambiarla(self):
        self.cajero.debe_cambiar_password = True
        self.cajero.save()

        response = self.client.post(
            reverse("users:login"),
            {"username": self.cajero.correo, "password": "CajeroPass123"},
        )

        self.assertRedirects(response, reverse("users:password_change"))

    def test_usuario_inactivo_no_puede_iniciar_sesion(self):
        self.cajero.estado = Usuario.Estado.INACTIVO
        self.cajero.save()

        response = self.client.post(
            reverse("users:login"),
            {"username": self.cajero.correo, "password": "CajeroPass123"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.wsgi_request.user.is_authenticated)

    def test_cambio_de_contrasena(self):
        self.client.force_login(self.cajero)

        response = self.client.post(
            reverse("users:password_change"),
            {
                "old_password": "CajeroPass123",
                "new_password1": "NuevaClave456!",
                "new_password2": "NuevaClave456!",
            },
        )

        self.assertRedirects(response, reverse("users:password_change_done"))
        self.cajero.refresh_from_db()
        self.assertTrue(self.cajero.check_password("NuevaClave456!"))

    def test_cambio_de_contrasena_limpia_bandera(self):
        self.cajero.debe_cambiar_password = True
        self.cajero.save()
        self.client.force_login(self.cajero)

        self.client.post(
            reverse("users:password_change"),
            {
                "old_password": "CajeroPass123",
                "new_password1": "NuevaClave456!",
                "new_password2": "NuevaClave456!",
            },
        )

        self.cajero.refresh_from_db()
        self.assertFalse(self.cajero.debe_cambiar_password)

    @override_settings(FORCE_PASSWORD_CHANGE=True)
    def test_middleware_fuerza_cambio_de_contrasena(self):
        self.cajero.debe_cambiar_password = True
        self.cajero.save()
        self.client.force_login(self.cajero)

        response = self.client.get(reverse("users:perfil"))

        self.assertRedirects(response, reverse("users:password_change"))

    def test_perfil_muestra_al_usuario_autenticado(self):
        self.client.force_login(self.cajero)

        response = self.client.get(reverse("users:perfil"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["usuario"], self.cajero)

    def test_formulario_de_recuperacion_responde(self):
        response = self.client.get(reverse("users:password_reset"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "users/password_reset_form.html")

    def test_recuperacion_envia_correo(self):
        response = self.client.post(
            reverse("users:password_reset"),
            {"email": self.cajero.correo},
        )

        self.assertRedirects(response, reverse("users:password_reset_done"))
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn(self.cajero.correo, mail.outbox[0].to)

    def test_flujo_de_recuperacion_de_contrasena(self):
        uidb64 = urlsafe_base64_encode(force_bytes(self.cajero.pk))
        token = default_token_generator.make_token(self.cajero)
        confirm_url = reverse(
            "users:password_reset_confirm",
            kwargs={"uidb64": uidb64, "token": token},
        )

        response = self.client.get(confirm_url)
        self.assertEqual(response.status_code, 302)

        response = self.client.post(
            response.url,
            {
                "new_password1": "NuevaClave456!",
                "new_password2": "NuevaClave456!",
            },
        )

        self.assertRedirects(response, reverse("users:password_reset_complete"))
        self.cajero.refresh_from_db()
        self.assertTrue(self.cajero.check_password("NuevaClave456!"))

    def test_raiz_requiere_login(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("users:login"), response.url)

    def test_raiz_muestra_el_panel_autenticado(self):
        self.client.force_login(self.admin)

        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "dashboard.html")
