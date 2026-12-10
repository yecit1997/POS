import uuid

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.utils.translation import gettext_lazy as _


class UsuarioManager(BaseUserManager):
    """Manager for the custom user model, based on email authentication."""

    use_in_migrations = True

    def _create_user(self, correo, password, **extra_fields):
        if not correo:
            raise ValueError("El correo electrónico es obligatorio.")

        correo = self.normalize_email(correo).strip().lower()
        usuario = self.model(correo=correo, **extra_fields)
        usuario.set_password(password)
        usuario.save(using=self._db)
        return usuario

    def create_user(self, correo, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(correo, password, **extra_fields)

    def create_superuser(self, correo, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("rol", Usuario.Rol.ADMINISTRADOR)
        extra_fields.setdefault("estado", Usuario.Estado.ACTIVO)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("El superusuario debe tener is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("El superusuario debe tener is_superuser=True.")

        return self._create_user(correo, password, **extra_fields)


class Usuario(AbstractBaseUser, PermissionsMixin):
    """Custom user model for the POS project."""

    class Rol(models.TextChoices):
        ADMINISTRADOR = "administrador", _("Administrador")
        GERENTE = "gerente", _("Gerente")
        SUPERVISOR = "supervisor", _("Supervisor")
        CAJERO = "cajero", _("Cajero")
        VENDEDOR = "vendedor", _("Vendedor")
        ALMACENISTA = "almacenista", _("Almacenista")

    class Estado(models.TextChoices):
        ACTIVO = "activo", _("Activo")
        INACTIVO = "inactivo", _("Inactivo")
        SUSPENDIDO = "suspendido", _("Suspendido")
        BLOQUEADO = "bloqueado", _("Bloqueado")

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        verbose_name=_("ID"),
    )
    correo = models.EmailField(
        unique=True,
        verbose_name=_("correo electrónico"),
    )
    nombre = models.CharField(max_length=150, verbose_name=_("nombre"))
    apellido = models.CharField(max_length=150, verbose_name=_("apellido"))
    telefono = models.CharField(
        max_length=20,
        blank=True,
        verbose_name=_("teléfono"),
    )
    direccion = models.CharField(
        max_length=255,
        blank=True,
        verbose_name=_("dirección"),
    )
    rol = models.CharField(
        max_length=20,
        choices=Rol.choices,
        default=Rol.CAJERO,
        verbose_name=_("rol"),
    )
    estado = models.CharField(
        max_length=20,
        choices=Estado.choices,
        default=Estado.ACTIVO,
        verbose_name=_("estado"),
    )

    # Additional employee / POS related fields.
    codigo_empleado = models.CharField(
        max_length=30,
        unique=True,
        null=True,
        blank=True,
        verbose_name=_("código de empleado"),
    )
    documento_identidad = models.CharField(
        max_length=30,
        blank=True,
        verbose_name=_("documento de identidad"),
    )
    fecha_ingreso = models.DateField(
        null=True,
        blank=True,
        verbose_name=_("fecha de ingreso"),
    )
    sucursal = models.CharField(
        max_length=120,
        blank=True,
        verbose_name=_("sucursal"),
    )
    foto = models.ImageField(
        upload_to="usuarios/fotos/",
        null=True,
        blank=True,
        verbose_name=_("foto"),
    )
    debe_cambiar_password = models.BooleanField(
        default=False,
        verbose_name=_("debe cambiar la contraseña"),
    )
    notas = models.TextField(blank=True, verbose_name=_("notas"))

    is_staff = models.BooleanField(
        default=False,
        verbose_name=_("acceso al admin"),
    )
    creado_en = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_("creado en"),
    )
    actualizado_en = models.DateTimeField(
        auto_now=True,
        verbose_name=_("actualizado en"),
    )

    objects = UsuarioManager()

    USERNAME_FIELD = "correo"
    EMAIL_FIELD = "correo"
    REQUIRED_FIELDS = ["nombre", "apellido"]

    class Meta:
        verbose_name = _("usuario")
        verbose_name_plural = _("usuarios")
        ordering = ["apellido", "nombre"]

    def __str__(self):
        return self.nombre_completo or self.correo

    @property
    def nombre_completo(self):
        return f"{self.nombre} {self.apellido}".strip()

    def get_full_name(self):
        return self.nombre_completo

    def get_short_name(self):
        return self.nombre

    @property
    def is_active(self):
        """Allow Django authentication only for active users."""
        return self.estado == self.Estado.ACTIVO

    def save(self, *args, **kwargs):
        if self.correo:
            self.correo = self.correo.strip().lower()
        super().save(*args, **kwargs)
