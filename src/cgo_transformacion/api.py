"""API pública de Python para registrar y consultar posiciones transformadas."""

from __future__ import annotations

from cgo_transformacion.almacen import AlmacenPosiciones
from cgo_transformacion.position import transform_position

__all__ = ["registrar_posicion", "obtener_posiciones_transformadas"]

_ALMACEN_POR_DEFECTO = AlmacenPosiciones()


def registrar_posicion(
    frame: dict[str, object],
    almacen: AlmacenPosiciones = _ALMACEN_POR_DEFECTO,
) -> dict[str, object]:
    """Transforma una trama y la guarda en el almacén.

    Si ``transform_position`` lanza ``ValueError``, la trama no se guarda y
    la excepción se propaga.

    Returns:
        Copia de la posición transformada, con ``event_timestamp``.
    """
    resultado = transform_position(frame)
    almacen.guardar(resultado)
    return resultado


def obtener_posiciones_transformadas(
    almacen: AlmacenPosiciones = _ALMACEN_POR_DEFECTO,
) -> list[dict[str, object]]:
    """Devuelve todas las posiciones transformadas registradas, en orden de llegada.

    Devuelve la lista completa, sin paginación ni filtros. Si no hay posiciones
    registradas, devuelve una lista vacía. Cada elemento es una copia
    independiente: modificarlos no altera el almacén.
    """
    return almacen.listar_todas()
