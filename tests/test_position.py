import pytest

from cgo_transformacion.position import transform_position


def _frame(**overrides):
    frame = {
        "frame_type": "position",
        "device_id": "DEV-001",
        "latitude": -12.0464,
        "longitude": -77.0428,
        "device_timestamp": "2026-01-02T03:04:05Z",
    }
    frame.update(overrides)
    return frame


def test_z_timestamp_sets_event_timestamp_and_preserves_properties():
    frame = _frame()
    result = transform_position(frame)

    assert result["event_timestamp"] == "2026-01-02T03:04:05Z"
    for key, value in frame.items():
        assert result[key] == value
    assert "event_timestamp" not in frame


def test_explicit_offset_is_accepted_and_copied_verbatim():
    result = transform_position(_frame(device_timestamp="2026-01-02T03:04:05.123-05:00"))

    assert result["event_timestamp"] == "2026-01-02T03:04:05.123-05:00"
    assert result["device_timestamp"] == "2026-01-02T03:04:05.123-05:00"


def test_missing_device_timestamp_raises():
    frame = _frame()
    del frame["device_timestamp"]

    with pytest.raises(ValueError, match="device_timestamp"):
        transform_position(frame)


def test_none_device_timestamp_raises():
    with pytest.raises(ValueError, match="obligatorio"):
        transform_position(_frame(device_timestamp=None))


@pytest.mark.parametrize(
    "value",
    [
        "not-a-date",
        "2026/01/02 03:04:05Z",
        "2026-13-02T03:04:05Z",
        "2026-01-02T25:00:00Z",
        "2026-01-02",
        12345,
    ],
)
def test_malformed_device_timestamp_raises(value):
    with pytest.raises(ValueError, match="device_timestamp"):
        transform_position(_frame(device_timestamp=value))


@pytest.mark.parametrize("value", ["2026-01-02T03:04:05", "2026-01-02T03:04:05.5"])
def test_timestamp_without_timezone_raises(value):
    with pytest.raises(ValueError, match="zona horaria"):
        transform_position(_frame(device_timestamp=value))


@pytest.mark.parametrize("frame_type", ["event", "heartbeat", "", None])
def test_unsupported_frame_type_raises(frame_type):
    with pytest.raises(ValueError, match="Tipo de trama no soportado"):
        transform_position(_frame(frame_type=frame_type))


def test_missing_frame_type_raises():
    frame = _frame()
    del frame["frame_type"]

    with pytest.raises(ValueError, match="Tipo de trama no soportado"):
        transform_position(frame)


@pytest.mark.parametrize(
    ("device_id", "expected"),
    [
        ("DEV-001", "dev-001"),
        ("  DEV-001  ", "dev-001"),
        ("dev-002", "dev-002"),
        ("\tVeh_Ab 3\n", "veh_ab 3"),
        ("ABC123", "abc123"),
    ],
)
def test_vehicle_id_is_canonical_for_valid_frames(device_id, expected):
    result = transform_position(_frame(device_id=device_id, device_timestamp="2026-01-02T03:04:05-05:00"))

    assert result["vehicle_id"] == expected
    assert isinstance(result["vehicle_id"], str)
    assert result["vehicle_id"] == result["vehicle_id"].strip()
    assert result["vehicle_id"] == result["vehicle_id"].lower()
    # device_id se conserva sin cambios.
    assert result["device_id"] == device_id


def test_vehicle_id_is_not_added_to_input_frame():
    frame = _frame()
    transform_position(frame)

    assert "vehicle_id" not in frame


@pytest.mark.parametrize("device_id", [None, "", "   ", "\t\n"])
def test_missing_or_blank_device_id_gives_null_vehicle_id(device_id):
    frame = _frame()
    if device_id is None:
        del frame["device_id"]
    else:
        frame["device_id"] = device_id

    result = transform_position(frame)

    assert "vehicle_id" in result
    assert result["vehicle_id"] is None


@pytest.mark.parametrize("device_id", [12345, ["DEV-001"], {"id": "DEV-001"}])
def test_non_string_device_id_gives_null_vehicle_id(device_id):
    result = transform_position(_frame(device_id=device_id))

    assert "vehicle_id" in result
    assert result["vehicle_id"] is None
