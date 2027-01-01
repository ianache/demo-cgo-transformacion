import pytest

from cgo_transformacion.almacen import AlmacenPosiciones
from cgo_transformacion.api import obtener_posiciones_transformadas, registrar_posicion
from cgo_transformacion.position import transform_position


def _frame(**overrides):
    """Genera una trama de posición ficticia válida."""
    frame = {
        "frame_type": "position",
        "device_id": "DEV-001",
        "latitude": -12.0464,
        "longitude": -77.0428,
        "device_timestamp": "2026-01-02T03:04:05Z",
    }
    frame.update(overrides)
    return frame


def test_returns_all_positions_in_arrival_order_equal_to_transform_output():
    almacen = AlmacenPosiciones()
    frames = [
        _frame(device_id="DEV-001", device_timestamp="2026-01-02T03:04:05Z"),
        _frame(device_id="DEV-002", device_timestamp="2026-01-02T03:04:06-05:00"),
        _frame(device_id="DEV-001", device_timestamp="2026-01-02T03:04:07.250Z"),
    ]

    for frame in frames:
        registrar_posicion(frame, almacen=almacen)

    resultado = obtener_posiciones_transformadas(almacen=almacen)

    esperado = [transform_position(frame) for frame in frames]
    assert resultado == esperado
    assert [r["event_timestamp"] for r in resultado] == [
        "2026-01-02T03:04:05Z",
        "2026-01-02T03:04:06-05:00",
        "2026-01-02T03:04:07.250Z",
    ]


def test_vehicle_id_matches_transform_position_for_each_frame():
    almacen = AlmacenPosiciones()
    frames = [
        _frame(device_id="DEV-001", device_timestamp="2026-01-02T03:04:05Z"),
        _frame(device_id="  dev-002 ", device_timestamp="2026-01-02T03:04:06-05:00"),
        _frame(device_id="", device_timestamp="2026-01-02T03:04:07.250Z"),
    ]

    devueltos = [registrar_posicion(frame, almacen=almacen) for frame in frames]
    guardados = obtener_posiciones_transformadas(almacen=almacen)

    esperados = [transform_position(frame)["vehicle_id"] for frame in frames]
    assert [r["vehicle_id"] for r in devueltos] == esperados
    assert [g["vehicle_id"] for g in guardados] == esperados
    assert esperados == ["dev-001", "dev-002", None]


def test_returns_empty_list_when_no_positions_registered():
    assert obtener_posiciones_transformadas(almacen=AlmacenPosiciones()) == []


def test_invalid_frame_is_not_stored_nor_returned():
    almacen = AlmacenPosiciones()
    registrar_posicion(_frame(device_id="DEV-001"), almacen=almacen)

    with pytest.raises(ValueError):
        registrar_posicion(_frame(device_timestamp="no-es-fecha"), almacen=almacen)
    with pytest.raises(ValueError):
        registrar_posicion(_frame(frame_type="heartbeat"), almacen=almacen)
    with pytest.raises(ValueError):
        registrar_posicion(_frame(device_timestamp="2026-01-02T03:04:05"), almacen=almacen)

    resultado = obtener_posiciones_transformadas(almacen=almacen)

    assert len(resultado) == 1
    assert resultado[0]["device_id"] == "DEV-001"
    assert resultado[0]["vehicle_id"] == "dev-001"


def test_mutating_returned_list_does_not_alter_store():
    almacen = AlmacenPosiciones()
    registrar_posicion(_frame(device_id="DEV-001"), almacen=almacen)

    primera = obtener_posiciones_transformadas(almacen=almacen)
    primera[0]["device_id"] = "MODIFICADO"
    primera[0]["event_timestamp"] = "1999-01-01T00:00:00Z"
    primera.append(_frame(device_id="EXTRA"))

    segunda = obtener_posiciones_transformadas(almacen=almacen)

    assert len(segunda) == 1
    assert segunda[0]["device_id"] == "DEV-001"
    assert segunda[0]["event_timestamp"] == "2026-01-02T03:04:05Z"


def test_mutating_input_frame_after_registration_does_not_alter_store():
    almacen = AlmacenPosiciones()
    frame = _frame(device_id="DEV-001")
    registrar_posicion(frame, almacen=almacen)

    frame["device_id"] = "CAMBIADO"

    resultado = obtener_posiciones_transformadas(almacen=almacen)
    assert resultado[0]["device_id"] == "DEV-001"


def test_default_store_is_used_when_no_store_is_given():
    # Solo verifica el contrato de la API por defecto; no depende del orden global.
    antes = len(obtener_posiciones_transformadas())
    registrar_posicion(_frame(device_id="DEV-DEFECTO"))

    despues = obtener_posiciones_transformadas()
    assert len(despues) == antes + 1
    assert despues[-1]["device_id"] == "DEV-DEFECTO"
