import uuid

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.db.models.functions import Lower
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from core.validators import validate_image_size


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

    def activos(self):
        """Users that can authenticate (``estado`` is the source of truth)."""
        return self.filter(estado=self.model.Estado.ACTIVO)

    def inactivos(self):
        """Users that must not authenticate."""
        return self.exclude(estado=self.model.Estado.ACTIVO)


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
        default=uuid.uuid7,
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
    sucursal = models.ForeignKey(
        "organization.Sucursal",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="usuarios",
        verbose_name=_("sucursal"),
    )
    foto = models.ImageField(
        upload_to="usuarios/fotos/",
        null=True,
        blank=True,
        validators=[validate_image_size],
        verbose_name=_("foto"),
    )
    debe_cambiar_password = models.BooleanField(
        default=False,
        verbose_name=_("debe cambiar la contraseña"),
    )
    notas = models.TextField(blank=True, verbose_name=_("notas"))
    fecha_baja = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_("fecha de baja"),
    )
    motivo_baja = models.TextField(
        blank=True,
        verbose_name=_("motivo de baja"),
    )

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
        ordering = ["apellido", "nombre", "id"]
        constraints = [
            models.UniqueConstraint(
                Lower("correo"),
                name="unique_usuario_correo_lower",
            ),
        ]
        indexes = [
            models.Index(fields=["rol"], name="usuario_rol_idx"),
            models.Index(fields=["estado"], name="usuario_estado_idx"),
        ]

    def __str__(self):
        return self.nombre_completo or self.correo

    @property
    def nombre_completo(self):
        return f"{self.nombre} {self.apellido}".strip()

    def get_full_name(self):
        return self.nombre_completo

    def get_short_name(self):
        return self.nombre

    def get_absolute_url(self):
        return reverse("users:detail", kwargs={"pk": self.pk})

    @property
    def puede_gestionar_usuarios(self):
        """Whether the user can manage other users.

        ``is_staff`` only grants access to Django's admin site; it does not
        grant user-management rights inside the POS. Authorization here is
        based on an explicit permission or the administrator business role.
        This rule is centralized so it can be replaced by Django groups and
        permissions without changing views or templates.
        """
        return (
            self.is_superuser
            or self.has_perm("users.change_usuario")
            or self.rol == self.Rol.ADMINISTRADOR
        )

    @property
    def puede_vender(self):
        return self.is_superuser or self.rol in {
            self.Rol.ADMINISTRADOR,
            self.Rol.GERENTE,
            self.Rol.SUPERVISOR,
            self.Rol.CAJERO,
            self.Rol.VENDEDOR,
        }

    @property
    def puede_gestionar_catalogo(self):
        return self.is_superuser or self.rol in {
            self.Rol.ADMINISTRADOR,
            self.Rol.GERENTE,
            self.Rol.SUPERVISOR,
            self.Rol.ALMACENISTA,
        }

    @property
    def puede_gestionar_inventario(self):
        return self.is_superuser or self.rol in {
            self.Rol.ADMINISTRADOR,
            self.Rol.GERENTE,
            self.Rol.SUPERVISOR,
            self.Rol.ALMACENISTA,
        }

    @property
    def puede_gestionar_compras(self):
        return self.is_superuser or self.rol in {
            self.Rol.ADMINISTRADOR,
            self.Rol.GERENTE,
            self.Rol.SUPERVISOR,
            self.Rol.ALMACENISTA,
        }

    @property
    def puede_gestionar_caja(self):
        return self.is_superuser or self.rol in {
            self.Rol.ADMINISTRADOR,
            self.Rol.GERENTE,
            self.Rol.SUPERVISOR,
            self.Rol.CAJERO,
        }

    @property
    def puede_gestionar_clientes(self):
        return self.puede_vender

    @property
    def puede_gestionar_sucursales(self):
        return self.is_superuser or self.rol in {
            self.Rol.ADMINISTRADOR,
            self.Rol.GERENTE,
        }

    @property
    def is_active(self):
        """Allow Django authentication only for active users."""
        return self.estado == self.Estado.ACTIVO

    def save(self, *args, **kwargs):
        if self.correo:
            self.correo = self.correo.strip().lower()

        if self.estado == self.Estado.ACTIVO:
            # Reactivating a user clears any previous "baja" information.
            self.fecha_baja = None
            self.motivo_baja = ""
        elif self.estado == self.Estado.INACTIVO:
            if not self.fecha_baja:
                self.fecha_baja = timezone.now()
        else:
            # Suspended/blocked users are not "baja"; keep that information
            # reserved for users that have actually been deactivated.
            self.fecha_baja = None
            self.motivo_baja = ""

        # Keep the derived fields in sync when callers use ``update_fields``.
        update_fields = kwargs.get("update_fields")
        if update_fields is not None:
            kwargs["update_fields"] = set(update_fields) | {"fecha_baja", "motivo_baja"}

        super().save(*args, **kwargs)
