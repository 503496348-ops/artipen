"""Strict JSON-schema edge checks for generated writing artifacts."""
from __future__ import annotations

from datetime import date
from typing import Any, Mapping


def schema_const_to_literal_hint(schema: Mapping[str, Any]) -> dict[str, Any]:
    """Return a normalized schema where const values are represented explicitly."""
    out = dict(schema)
    if "const" in out:
        out["enum"] = [out.pop("const")]
    if out.get("type") == "object":
        out["properties"] = {k: schema_const_to_literal_hint(v) for k, v in out.get("properties", {}).items()}
    return out


def validate_iso_date(value: str) -> bool:
    if len(value) != 10 or value[4] != "-" or value[7] != "-":
        return False
    year, month, day = value.split("-")
    if day == "00" or month == "00":
        return False
    try:
        date(int(year), int(month), int(day))
    except ValueError:
        return False
    return True
