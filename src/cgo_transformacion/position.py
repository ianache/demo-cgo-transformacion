"""Transformación de tramas de posición del dispositivo."""

from __future__ import annotations

import copy
import re
from datetime import datetime

__all__ = ["transform_position"]

_SUPPORTED_FRAME_TYPE = "position"
_TIMESTAMP_FIELD = "device_timestamp"
_EVENT_TIMESTAMP_FIELD = "event_timestamp"
_DEVICE_ID_FIELD = "device_id"
_VEHICLE_ID_FIELD = "vehicle_id"

# RFC 3339 (section 5.6): date-time con 'T' o espacio, offset 'Z' o ±HH:MM obligatorio.
_RFC3339_PATTERN = re.compile(
    r"^(\d{4})-(\d{2})-(\d{2})[Tt ](\d{2}):(\d{2}):(\d{2})(\.\d+)?"
    r"([Zz]|[+-]\d{2}:\d{2})$"
)

# Fecha-hora sin offset: se rechaza con un mensaje específico de zona horaria.
_NAIVE_DATETIME_PATTERN = re.compile(
    r"^\d{4}-\d{2}-\d{2}[Tt ]\d{2}:\d{2}:\d{2}(\.\d+)?$"
)


def _validate_device_timestamp(value: object) -> str:
    """Valida que device_timestamp sea RFC 3339 con zona horaria explícita."""
    if value is None:
        raise ValueError(f"'{_TIMESTAMP_FIELD}' es obligatorio y no está presente en la trama")
    if not isinstance(value, str):
        raise ValueError(
            f"'{_TIMESTAMP_FIELD}' debe ser una cadena RFC 3339, "
            f"se recibió {type(value).__name__}"
        )

    match = _RFC3339_PATTERN.match(value)
    if match is None and _NAIVE_DATETIME_PATTERN.match(value):
        raise ValueError(
            f"'{_TIMESTAMP_FIELD}' debe incluir zona horaria (Z u offset explícito): {value!r}"
        )
    if match is None:
        raise ValueError(
            f"'{_TIMESTAMP_FIELD}' tiene un formato inválido: {value!r}. "
            "Se espera RFC 3339 con offset explícito, por ejemplo '2026-01-02T03:04:05Z' "
            "o '2026-01-02T03:04:05-05:00'"
        )

    # Validación semántica (rangos de mes, día, hora, etc.) y zona horaria.
    normalized = value[:-1] + "+00:00" if value[-1] in "Zz" else value
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError as exc:
        raise ValueError(
            f"'{_TIMESTAMP_FIELD}' contiene una fecha u hora fuera de rango: {value!r}"
        ) from exc

    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(
            f"'{_TIMESTAMP_FIELD}' debe incluir zona horaria (Z u offset explícito): {value!r}"
        )

    return value


def _normalize_vehicle_id(value: object) -> str | None:
    """Deriva ``vehicle_id`` de ``device_id`` con formato canónico.

    Regla: string, sin espacios al inicio/final, en minúsculas. Si el valor
    falta, no es string o queda vacío tras recortarlo, devuelve ``None``.
    """
    if not isinstance(value, str):
        return None
    normalized = value.strip().lower()
    return normalized or None


def transform_position(frame: dict[str, object]) -> dict[str, object]:
    """Transforma una trama de posición agregando ``event_timestamp`` y ``vehicle_id``.

    ``event_timestamp`` toma exactamente el valor de ``device_timestamp``; nunca
    se usa la hora de procesamiento. ``vehicle_id`` es el ``device_id`` normalizado
    (ver ``_normalize_vehicle_id``) y es ``None`` si no hay un valor utilizable.
    ``device_id`` se conserva sin cambios. La trama de entrada no se modifica.

    Raises:
        ValueError: si ``frame_type`` no es ``"position"``, o si
            ``device_timestamp`` está ausente, malformado o no tiene zona horaria.
    """
    if not isinstance(frame, dict):
        raise ValueError(f"La trama debe ser un dict, se recibió {type(frame).__name__}")

    frame_type = frame.get("frame_type")
    if frame_type != _SUPPORTED_FRAME_TYPE:
        raise ValueError(
            f"Tipo de trama no soportado: {frame_type!r}. "
            f"Solo se acepta {_SUPPORTED_FRAME_TYPE!r}"
        )

    device_timestamp = _validate_device_timestamp(frame.get(_TIMESTAMP_FIELD))

    result = copy.deepcopy(frame)
    result[_EVENT_TIMESTAMP_FIELD] = device_timestamp
    result[_VEHICLE_ID_FIELD] = _normalize_vehicle_id(frame.get(_DEVICE_ID_FIELD))
    return result
