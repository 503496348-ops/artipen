from artipen.schema_edge_guard import schema_const_to_literal_hint, validate_iso_date


def test_const_is_normalized_to_single_literal_enum():
    schema = {"type": "object", "properties": {"kind": {"const": "article"}}}
    assert schema_const_to_literal_hint(schema)["properties"]["kind"]["enum"] == ["article"]


def test_date_rejects_zero_day():
    assert validate_iso_date("2026-07-03") is True
    assert validate_iso_date("2026-07-00") is False
