from django.db import IntegrityError, transaction
from django.test import TestCase

from apps.users.models import Usuario


class UsuarioModelTests(TestCase):
    def crear_usuario(self, **overrides):
        data = {
            "correo": "ana@example.com",
            "password": "ClaveSegura123",
            "nombre": "Ana",
            "apellido": "Pérez",
        }
        data.update(overrides)
        return Usuario.objects.create_user(**data)

    def test_id_es_uuid_version_7(self):
        usuario = self.crear_usuario()

        self.assertEqual(usuario.id.version, 7)

    def test_correo_se_normaliza_a_minusculas(self):
        usuario = self.crear_usuario(correo="  Ana@Example.COM ")

        self.assertEqual(usuario.correo, "ana@example.com")

    def test_nombre_completo_y_url_absoluta(self):
        usuario = self.crear_usuario()

        self.assertEqual(usuario.nombre_completo, "Ana Pérez")
        self.assertTrue(usuario.get_absolute_url().endswith(f"/{usuario.pk}/"))

    def test_is_active_se_deriva_del_estado(self):
        usuario = self.crear_usuario()
        self.assertTrue(usuario.is_active)

        usuario.estado = Usuario.Estado.SUSPENDIDO
        usuario.save()

        self.assertFalse(usuario.is_active)

    def test_baja_logica_registra_fecha(self):
        usuario = self.crear_usuario()

        usuario.estado = Usuario.Estado.INACTIVO
        usuario.motivo_baja = "Renuncia"
        usuario.save()
        usuario.refresh_from_db()

        self.assertIsNotNone(usuario.fecha_baja)
        self.assertEqual(usuario.motivo_baja, "Renuncia")

    def test_reactivacion_limpia_datos_de_baja(self):
        usuario = self.crear_usuario()
        usuario.estado = Usuario.Estado.INACTIVO
        usuario.motivo_baja = "Renuncia"
        usuario.save()

        usuario.estado = Usuario.Estado.ACTIVO
        usuario.save()
        usuario.refresh_from_db()

        self.assertIsNone(usuario.fecha_baja)
        self.assertEqual(usuario.motivo_baja, "")

    def test_superusuario_tiene_acceso_de_gestion(self):
        usuario = Usuario.objects.create_superuser(
            correo="root@example.com",
            password="ClaveSegura123",
            nombre="Root",
            apellido="Admin",
        )

        self.assertTrue(usuario.is_staff)
        self.assertTrue(usuario.is_superuser)
        self.assertEqual(usuario.rol, Usuario.Rol.ADMINISTRADOR)
        self.assertTrue(usuario.puede_gestionar_usuarios)

    def test_administrador_por_rol_puede_gestionar(self):
        usuario = self.crear_usuario(rol=Usuario.Rol.ADMINISTRADOR)

        self.assertTrue(usuario.puede_gestionar_usuarios)

    def test_cajero_no_puede_gestionar(self):
        usuario = self.crear_usuario(rol=Usuario.Rol.CAJERO)

        self.assertFalse(usuario.puede_gestionar_usuarios)

    def test_is_staff_por_si_solo_no_otorga_gestion_de_usuarios(self):
        usuario = self.crear_usuario(rol=Usuario.Rol.CAJERO, is_staff=True)

        self.assertFalse(usuario.puede_gestionar_usuarios)

    def test_manager_filtra_por_estado(self):
        activo = self.crear_usuario(correo="activo@example.com")
        inactivo = self.crear_usuario(
            correo="inactivo@example.com",
            estado=Usuario.Estado.INACTIVO,
        )

        self.assertEqual(list(Usuario.objects.activos()), [activo])
        self.assertEqual(list(Usuario.objects.inactivos()), [inactivo])

    def test_correo_duplicado_ignora_mayusculas(self):
        self.crear_usuario(correo="ana@example.com")

        with self.assertRaises(IntegrityError), transaction.atomic():
            # bulk_create bypasses the model save() so the database-level
            # case-insensitive constraint is what rejects the duplicate.
            Usuario.objects.bulk_create(
                [
                    Usuario(
                        correo="ANA@EXAMPLE.COM",
                        nombre="Otra",
                        apellido="Persona",
                    )
                ]
            )
