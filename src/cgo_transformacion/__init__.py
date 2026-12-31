"""Paquete de transformación de tramas CGo."""

from cgo_transformacion.almacen import AlmacenPosiciones
from cgo_transformacion.api import obtener_posiciones_transformadas, registrar_posicion
from cgo_transformacion.position import transform_position

__all__ = [
    "AlmacenPosiciones",
    "obtener_posiciones_transformadas",
    "registrar_posicion",
    "transform_position",
]
