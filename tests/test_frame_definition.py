import pytest

from cgo_transformacion.frame_definition import FrameDefinitionRegistry

FRAME = "0012-DEV-001-12.5"

POSITION_FIELDS = [
    {"name": "sequence", "position": 0, "length": 4},
    {"name": "device", "position": 5, "length": 7},
    {"name": "speed", "position": 13, "length": 4},
]


@pytest.fixture
def registry():
    reg = FrameDefinitionRegistry()
    reg.register("gps_v1", POSITION_FIELDS)
    return reg


def _field(**overrides):
    field = {"name": "f", "position": 0, "length": 1}
    field.update(overrides)
    return field


def test_register_and_extract_returns_expected_fields(registry):
    result = registry.extract("gps_v1", FRAME)

    assert result == {"sequence": "0012", "device": "DEV-001", "speed": "12.5"}


def test_extract_returns_dict_with_string_values_without_type_conversion():
    reg = FrameDefinitionRegistry()
    raw = "0012|-5| 12.5 "
    reg.register(
        "mixed",
        [
            {"name": "a", "position": 0, "length": 4},
            {"name": "b", "position": 5, "length": 2},
            {"name": "c", "position": 8, "length": 6},
        ],
    )

    result = reg.extract("mixed", raw)

    assert isinstance(result, dict)
    assert set(result) == {"a", "b", "c"}
    assert all(isinstance(value, str) for value in result.values())
    assert result == {"a": "0012", "b": "-5", "c": " 12.5 "}


@pytest.mark.parametrize(
    ("raw_value", "expected"),
    [("0012", "0012"), ("-5", "-5"), (" 12.5 ", " 12.5 ")],
)
def test_values_are_returned_verbatim(raw_value, expected):
    reg = FrameDefinitionRegistry()
    reg.register("v", [{"name": "value", "position": 0, "length": len(raw_value)}])

    assert reg.extract("v", raw_value) == {"value": expected}


@pytest.mark.parametrize(
    ("raw", "position", "length", "expected"),
    [
        ("abcdef", 0, 3, "abc"),
        ("abcdef", 3, 3, "def"),
        ("abcdef", 2, 1, "c"),
        ("ñandú", 0, 2, "ña"),
        ("ñandú", 3, 2, "dú"),
        ("año-é", 4, 1, "é"),
    ],
)
def test_position_and_length_are_in_characters(raw, position, length, expected):
    reg = FrameDefinitionRegistry()
    reg.register("f", [{"name": "x", "position": position, "length": length}])

    assert reg.extract("f", raw) == {"x": expected}
    assert reg.extract("f", raw)["x"] == raw[position : position + length]


def test_characters_after_last_field_are_ignored(registry):
    result = registry.extract("gps_v1", FRAME + "EXTRA")

    assert result == {"sequence": "0012", "device": "DEV-001", "speed": "12.5"}


def test_fields_may_overlap():
    reg = FrameDefinitionRegistry()
    reg.register(
        "overlap",
        [
            {"name": "a", "position": 0, "length": 3},
            {"name": "b", "position": 2, "length": 2},
        ],
    )

    assert reg.extract("overlap", "abcd") == {"a": "abc", "b": "cd"}


def test_register_accepts_tuple_of_fields():
    reg = FrameDefinitionRegistry()
    reg.register("t", tuple(_field(name=n, position=i) for i, n in enumerate("ab")))

    assert reg.extract("t", "xy") == {"a": "x", "b": "y"}


def test_extract_does_not_modify_input_field_definitions():
    fields = [{"name": "a", "position": 0, "length": 2}]
    reg = FrameDefinitionRegistry()
    reg.register("d", fields)
    fields[0]["length"] = 5

    assert reg.extract("d", "ab") == {"a": "ab"}


def test_registering_same_name_again_raises(registry):
    with pytest.raises(ValueError, match="ya está registrada"):
        registry.register("gps_v1", POSITION_FIELDS)


def test_extract_unknown_name_raises(registry):
    with pytest.raises(ValueError, match="desconocida"):
        registry.extract("otra", FRAME)


@pytest.mark.parametrize("name", ["", "   "])
def test_empty_definition_name_raises(name):
    with pytest.raises(ValueError, match="no vacía"):
        FrameDefinitionRegistry().register(name, POSITION_FIELDS)


@pytest.mark.parametrize("name", [None, 123])
def test_non_string_definition_name_raises(name):
    with pytest.raises(ValueError, match="no vacía"):
        FrameDefinitionRegistry().register(name, POSITION_FIELDS)


@pytest.mark.parametrize("fields", [[], ()])
def test_empty_field_list_raises(fields):
    with pytest.raises(ValueError, match="no tiene campos"):
        FrameDefinitionRegistry().register("vacia", fields)


@pytest.mark.parametrize("fields", [None, "name", {"name": "a", "position": 0, "length": 1}])
def test_fields_must_be_list_or_tuple(fields):
    with pytest.raises(ValueError, match="lista de campos"):
        FrameDefinitionRegistry().register("x", fields)


@pytest.mark.parametrize("field", ["a", ("a", 0, 1), None])
def test_field_must_be_mapping(field):
    with pytest.raises(ValueError, match="mapping"):
        FrameDefinitionRegistry().register("x", [field])


@pytest.mark.parametrize(
    "field",
    [
        {"name": "a", "position": 0},
        {"name": "a", "length": 1},
        {"name": "a", "position": 0, "length": 1, "type": "int"},
    ],
)
def test_field_with_missing_or_extra_keys_raises(field):
    with pytest.raises(ValueError, match="exactamente las claves"):
        FrameDefinitionRegistry().register("x", [field])


@pytest.mark.parametrize("name", ["", "  "])
def test_empty_field_name_raises(name):
    with pytest.raises(ValueError, match="nombre del campo"):
        FrameDefinitionRegistry().register("x", [_field(name=name)])


def test_repeated_field_name_raises():
    fields = [_field(name="a", position=0), _field(name="a", position=1)]

    with pytest.raises(ValueError, match="repetido"):
        FrameDefinitionRegistry().register("x", fields)


def test_negative_position_raises():
    with pytest.raises(ValueError, match="negativa"):
        FrameDefinitionRegistry().register("x", [_field(position=-1)])


@pytest.mark.parametrize("length", [0, -3])
def test_length_below_one_raises(length):
    with pytest.raises(ValueError, match="al menos 1"):
        FrameDefinitionRegistry().register("x", [_field(length=length)])


@pytest.mark.parametrize("value", [1.0, "1", None, True, False])
def test_non_integer_position_raises(value):
    with pytest.raises(ValueError, match="entero"):
        FrameDefinitionRegistry().register("x", [_field(position=value)])


@pytest.mark.parametrize("value", [1.0, "1", None, True, False])
def test_non_integer_length_raises(value):
    with pytest.raises(ValueError, match="entero"):
        FrameDefinitionRegistry().register("x", [_field(length=value)])


@pytest.mark.parametrize("raw", [None, 12345, b"abcdef", ["a", "b"]])
def test_non_string_raw_raises(registry, raw):
    with pytest.raises(ValueError, match="cadena"):
        registry.extract("gps_v1", raw)


def test_raw_shorter_than_field_raises(registry):
    with pytest.raises(ValueError, match="más corta"):
        registry.extract("gps_v1", "0012-DEV-00")


def test_raw_one_character_short_of_last_field_raises():
    reg = FrameDefinitionRegistry()
    reg.register("f", [{"name": "x", "position": 2, "length": 3}])

    with pytest.raises(ValueError, match="más corta"):
        reg.extract("f", "abcd")


def test_failed_register_leaves_registry_unchanged():
    reg = FrameDefinitionRegistry()
    bad_fields = [
        {"name": "ok", "position": 0, "length": 1},
        {"name": "bad", "position": 1, "length": 0},
    ]

    with pytest.raises(ValueError):
        reg.register("parcial", bad_fields)

    with pytest.raises(ValueError, match="desconocida"):
        reg.extract("parcial", "xy")

    # El mismo nombre sigue disponible tras el fallo.
    reg.register("parcial", [{"name": "ok", "position": 0, "length": 1}])
    assert reg.extract("parcial", "xy") == {"ok": "x"}
