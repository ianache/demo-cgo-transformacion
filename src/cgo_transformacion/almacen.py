"""Almacén en memoria de posiciones transformadas."""

from __future__ import annotations

import copy
import threading

__all__ = ["AlmacenPosiciones"]


class AlmacenPosiciones:
    """Guarda posiciones transformadas en orden de llegada.

    Tanto al guardar como al listar se usan copias profundas, de modo que
    modificar una trama de entrada o la lista devuelta no altera el estado
    interno del almacén.
    """

    def __init__(self) -> None:
        self._posiciones: list[dict[str, object]] = []
        self._lock = threading.Lock()

    def guardar(self, posicion: dict[str, object]) -> None:
        """Guarda una copia profunda de una posición transformada."""
        copia = copy.deepcopy(posicion)
        with self._lock:
            self._posiciones.append(copia)

    def listar_todas(self) -> list[dict[str, object]]:
        """Devuelve copias profundas de todas las posiciones, en orden de llegada."""
        with self._lock:
            return copy.deepcopy(self._posiciones)
