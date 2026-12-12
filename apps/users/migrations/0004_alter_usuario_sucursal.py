from django.db import migrations, models
import django.db.models.deletion
from django.utils.text import slugify


def migrar_sucursales(apps, schema_editor):
    """Create ``Sucursal`` rows from the old free-text values and link users."""
    Usuario = apps.get_model("users", "Usuario")
    Sucursal = apps.get_model("organization", "Sucursal")

    cache = {}
    usuarios = Usuario.objects.exclude(sucursal__isnull=True).exclude(sucursal="")
    for usuario in usuarios.iterator():
        nombre = usuario.sucursal.strip()
        if not nombre:
            continue

        if nombre not in cache:
            base = slugify(nombre).upper()[:20] or "SUCURSAL"
            codigo = base
            sufijo = 2
            while Sucursal.objects.filter(codigo=codigo).exists():
                codigo = f"{base[:17]}-{sufijo}"
                sufijo += 1
            cache[nombre] = Sucursal.objects.create(codigo=codigo, nombre=nombre)

        usuario.sucursal_fk = cache[nombre]
        usuario.save(update_fields=["sucursal_fk"])


class Migration(migrations.Migration):

    dependencies = [
        ("organization", "0001_initial"),
        ("users", "0003_alter_usuario_options"),
    ]

    operations = [
        migrations.AddField(
            model_name="usuario",
            name="sucursal_fk",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="usuarios",
                to="organization.sucursal",
                verbose_name="sucursal",
            ),
        ),
        migrations.RunPython(migrar_sucursales, migrations.RunPython.noop),
        migrations.RemoveField(
            model_name="usuario",
            name="sucursal",
        ),
        migrations.RenameField(
            model_name="usuario",
            old_name="sucursal_fk",
            new_name="sucursal",
        ),
    ]
