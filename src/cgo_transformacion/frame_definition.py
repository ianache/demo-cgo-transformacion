"""Extracción de campos de tramas crudas de telemetría según una definición registrada."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

__all__ = ["FrameDefinitionRegistry"]

_FIELD_KEYS = frozenset({"name", "position", "length"})


def _validate_name(value: object, what: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{what} debe ser una cadena no vacía, se recibió {value!r}")
    return value


def _validate_int(value: object, field_name: str, key: str) -> int:
    # bool es subclase de int; se rechaza explícitamente.
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(
            f"'{key}' del campo {field_name!r} debe ser un entero, "
            f"se recibió {type(value).__name__}"
        )
    return value


class FrameDefinitionRegistry:
    """Registro en memoria de definiciones de trama.

    Cada definición es un nombre y una lista de campos. Cada campo tiene:

    - ``name``: nombre del campo (cadena no vacía, único dentro de la definición).
    - ``position``: posición de inicio en la trama, desde 0 (entero >= 0).
    - ``length``: número de caracteres del campo (entero >= 1).

    ``extract`` devuelve cadenas sin convertir tipos ni recortar espacios.
    """

    def __init__(self) -> None:
        self._definitions: dict[str, tuple[tuple[str, int, int], ...]] = {}

    def register(self, name: str, fields: Sequence[Mapping[str, object]]) -> None:
        """Registra una definición de trama con el nombre dado.

        Valida toda la definición antes de guardarla: si lanza ``ValueError``,
        el registro queda sin cambios.

        Raises:
            ValueError: si el nombre está vacío o ya está registrado, si ``fields``
                está vacío o no es lista/tupla, o si algún campo no tiene exactamente
                las claves ``name``, ``position`` y ``length``, tiene nombre vacío o
                repetido, ``position`` negativa, ``length`` menor que 1, o valores
                que no son enteros.
        """
        _validate_name(name, "El nombre de la definición")
        if name in self._definitions:
            raise ValueError(f"La definición {name!r} ya está registrada")

        if not isinstance(fields, (list, tuple)):
            raise ValueError(
                f"'fields' debe ser una lista de campos, se recibió {type(fields).__name__}"
            )
        if len(fields) == 0:
            raise ValueError(f"La definición {name!r} no tiene campos")

        validated: list[tuple[str, int, int]] = []
        seen: set[str] = set()
        for field in fields:
            if not isinstance(field, Mapping):
                raise ValueError(
                    f"Cada campo debe ser un mapping con name, position y length, "
                    f"se recibió {type(field).__name__}"
                )
            missing_or_extra = set(field.keys()) ^ _FIELD_KEYS
            if missing_or_extra:
                raise ValueError(
                    f"El campo {dict(field)!r} debe tener exactamente las claves "
                    "'name', 'position' y 'length'"
                )

            field_name = _validate_name(field["name"], "El nombre del campo")
            if field_name in seen:
                raise ValueError(f"El campo {field_name!r} está repetido en {name!r}")
            seen.add(field_name)

            position = _validate_int(field["position"], field_name, "position")
            if position < 0:
                raise ValueError(
                    f"'position' del campo {field_name!r} no puede ser negativa: {position}"
                )

            length = _validate_int(field["length"], field_name, "length")
            if length < 1:
                raise ValueError(
                    f"'length' del campo {field_name!r} debe ser al menos 1: {length}"
                )

            validated.append((field_name, position, length))

        self._definitions[name] = tuple(validated)

    def extract(self, name: str, raw: str) -> dict[str, str]:
        """Extrae los campos de ``raw`` según la definición ``name``.

        Devuelve un dict con una cadena por campo: ``raw[position:position + length]``.
        Las posiciones y longitudes se miden en caracteres. Los valores no se
        convierten ni se recortan. Los caracteres posteriores al último campo se ignoran.

        Raises:
            ValueError: si ``name`` no está registrado, si ``raw`` no es una cadena,
                o si ``raw`` es más corta que ``position + length`` de algún campo.
        """
        if name not in self._definitions:
            raise ValueError(f"Definición de trama desconocida: {name!r}")
        if not isinstance(raw, str):
            raise ValueError(f"'raw' debe ser una cadena, se recibió {type(raw).__name__}")

        fields = self._definitions[name]
        for field_name, position, length in fields:
            end = position + length
            if end > len(raw):
                raise ValueError(
                    f"La trama es más corta que el campo {field_name!r} de {name!r}: "
                    f"se requieren {end} caracteres y se recibieron {len(raw)}"
                )

        return {
            field_name: raw[position : position + length]
            for field_name, position, length in fields
        }
