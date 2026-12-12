from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum

from apps.cash.models import MovimientoCaja, SesionCaja
from apps.inventory.models import Existencia, MovimientoInventario

from .models import Pago, Venta


@transaction.atomic
def confirmar_venta(venta, usuario=None):
    """Turn a draft sale into a paid sale and update stock/cash.

    Validation happens before any inventory movement so a failed confirmation
    leaves the database untouched.
    """
    venta = Venta.objects.select_for_update().get(pk=venta.pk)

    if venta.estado != Venta.Estado.BORRADOR:
        raise ValidationError("Solo se pueden confirmar ventas en borrador.")

    detalles = list(venta.detalles.select_related("producto", "producto__unidad_medida"))
    if not detalles:
        raise ValidationError("La venta debe tener al menos un producto.")

    if venta.total <= 0:
        raise ValidationError("El total de la venta debe ser mayor que cero.")

    if venta.saldo_pendiente > 0:
        raise ValidationError(f"Faltan ${venta.saldo_pendiente:.2f} por cobrar antes de confirmar.")

    # Validate stock before writing anything.
    for detalle in detalles:
        producto = detalle.producto
        if not producto.controlar_stock:
            continue
        existencia = (
            Existencia.objects.select_for_update()
            .filter(producto=producto, sucursal=venta.sucursal)
            .first()
        )
        disponible = existencia.cantidad if existencia else Decimal("0")
        if disponible < detalle.cantidad and not producto.permite_venta_sin_stock:
            raise ValidationError(
                f"Stock insuficiente de {producto.nombre}: "
                f"disponible {disponible}, requerido {detalle.cantidad}."
            )

    for detalle in detalles:
        if detalle.producto.controlar_stock:
            MovimientoInventario.registrar(
                producto=detalle.producto,
                sucursal=venta.sucursal,
                cantidad=-detalle.cantidad,
                tipo=MovimientoInventario.Tipo.VENTA,
                usuario=usuario,
                referencia=venta.folio,
                motivo="Salida por venta",
            )

    efectivo = venta.pagos.filter(metodo=Pago.Metodo.EFECTIVO).aggregate(total=Sum("monto"))[
        "total"
    ] or Decimal("0")
    if efectivo:
        sesion = (
            SesionCaja.objects.select_for_update()
            .filter(sucursal=venta.sucursal, estado=SesionCaja.Estado.ABIERTA)
            .first()
        )
        if sesion:
            MovimientoCaja.objects.create(
                sesion_caja=sesion,
                tipo=MovimientoCaja.Tipo.VENTA,
                monto=efectivo,
                venta=venta,
                descripcion=f"Venta {venta.folio}",
                usuario=usuario,
            )

    venta.estado = Venta.Estado.PAGADA
    venta.save(update_fields=["estado", "actualizado_en"])
    return venta


@transaction.atomic
def cancelar_venta(venta, usuario=None):
    """Cancel a sale, reversing stock and cash when it was already paid."""
    venta = Venta.objects.select_for_update().get(pk=venta.pk)

    if venta.estado == Venta.Estado.CANCELADA:
        raise ValidationError("La venta ya está cancelada.")

    if venta.estado == Venta.Estado.PAGADA:
        for detalle in venta.detalles.select_related("producto"):
            if detalle.producto.controlar_stock:
                MovimientoInventario.registrar(
                    producto=detalle.producto,
                    sucursal=venta.sucursal,
                    cantidad=detalle.cantidad,
                    tipo=MovimientoInventario.Tipo.DEVOLUCION,
                    usuario=usuario,
                    referencia=venta.folio,
                    motivo="Reversión por cancelación de venta",
                )

        efectivo = venta.pagos.filter(metodo=Pago.Metodo.EFECTIVO).aggregate(total=Sum("monto"))[
            "total"
        ] or Decimal("0")
        if efectivo:
            sesion = (
                SesionCaja.objects.select_for_update()
                .filter(sucursal=venta.sucursal, estado=SesionCaja.Estado.ABIERTA)
                .first()
            )
            if sesion:
                MovimientoCaja.objects.create(
                    sesion_caja=sesion,
                    tipo=MovimientoCaja.Tipo.DEVOLUCION,
                    monto=-efectivo,
                    venta=venta,
                    descripcion=f"Cancelación de venta {venta.folio}",
                    usuario=usuario,
                )

    venta.estado = Venta.Estado.CANCELADA
    venta.save(update_fields=["estado", "actualizado_en"])
    return venta
