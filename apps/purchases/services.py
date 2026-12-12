"""Business operations for supplier purchases."""

from django.core.exceptions import ValidationError
from django.db import transaction

from apps.inventory.models import MovimientoInventario

from .models import Compra


@transaction.atomic
def recibir_compra(compra, usuario=None):
    """Mark a draft purchase as received and increase stock for each line."""
    compra = Compra.objects.select_for_update().get(pk=compra.pk)

    if compra.estado != Compra.Estado.BORRADOR:
        raise ValidationError("Solo se pueden recibir compras en borrador.")

    detalles = list(compra.detalles.select_related("producto"))
    if not detalles:
        raise ValidationError("La compra debe tener al menos un producto.")

    for detalle in detalles:
        if detalle.producto.controlar_stock:
            MovimientoInventario.registrar(
                producto=detalle.producto,
                sucursal=compra.sucursal,
                cantidad=detalle.cantidad,
                tipo=MovimientoInventario.Tipo.COMPRA,
                usuario=usuario,
                referencia=compra.folio,
                motivo=f"Recepción de compra {compra.folio}",
            )

    compra.estado = Compra.Estado.RECIBIDA
    compra.save(update_fields=["estado", "actualizado_en"])
    return compra


@transaction.atomic
def cancelar_compra(compra, usuario=None):
    """Cancel a purchase, reversing stock when it had already been received."""
    compra = Compra.objects.select_for_update().get(pk=compra.pk)

    if compra.estado == Compra.Estado.CANCELADA:
        raise ValidationError("La compra ya está cancelada.")

    if compra.estado == Compra.Estado.RECIBIDA:
        for detalle in compra.detalles.select_related("producto"):
            if detalle.producto.controlar_stock:
                MovimientoInventario.registrar(
                    producto=detalle.producto,
                    sucursal=compra.sucursal,
                    cantidad=-detalle.cantidad,
                    tipo=MovimientoInventario.Tipo.DEVOLUCION,
                    usuario=usuario,
                    referencia=compra.folio,
                    motivo=f"Cancelación de compra {compra.folio}",
                )

    compra.estado = Compra.Estado.CANCELADA
    compra.save(update_fields=["estado", "actualizado_en"])
    return compra
