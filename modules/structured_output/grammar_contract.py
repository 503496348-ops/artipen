"""Structured-output contracts with JSON CFG compilation and strict validation."""
from __future__ import annotations

from dataclasses import asdict, dataclass
import json
import re
from typing import Any, Dict, Iterable, List


@dataclass(frozen=True)
class FieldSpec:
    name: str
    type: str
    required: bool = True
    min_length: int = 0


@dataclass(frozen=True)
class ValidationIssue:
    field: str
    message: str


@dataclass(frozen=True)
class ContractResult:
    ok: bool
    data: Dict[str, Any]
    issues: List[ValidationIssue]

    def to_dict(self) -> dict:
        return {"ok": self.ok, "data": self.data, "issues": [asdict(issue) for issue in self.issues]}


def strip_json_wrappers(text: str) -> str:
    value = (text or "").strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", value, re.S | re.I)
    if fence:
        value = fence.group(1).strip()
    start, end = value.find("{"), value.rfind("}")
    return value[start:end + 1] if start >= 0 and end > start else value


def parse_object(text: str) -> Dict[str, Any]:
    return json.loads(strip_json_wrappers(text))


def _type_ok(value: Any, typ: str) -> bool:
    return {
        "str": isinstance(value, str),
        "list": isinstance(value, list),
        "dict": isinstance(value, dict),
        "int": isinstance(value, int) and not isinstance(value, bool),
        "float": isinstance(value, (int, float)) and not isinstance(value, bool),
        "bool": isinstance(value, bool),
    }.get(typ, True)


def validate_contract(text: str, fields: Iterable[FieldSpec]) -> ContractResult:
    issues: List[ValidationIssue] = []
    try:
        data = parse_object(text)
    except Exception as exc:
        return ContractResult(False, {}, [ValidationIssue("$", f"invalid json: {exc}")])
    for spec in fields:
        if spec.required and spec.name not in data:
            issues.append(ValidationIssue(spec.name, "missing required field"))
            continue
        if spec.name in data:
            value = data[spec.name]
            if not _type_ok(value, spec.type):
                issues.append(ValidationIssue(spec.name, f"expected {spec.type}"))
            if isinstance(value, str) and len(value.strip()) < spec.min_length:
                issues.append(ValidationIssue(spec.name, f"min length {spec.min_length}"))
    return ContractResult(not issues, data, issues)


_CFG_VALUE_RULES = {
    "str": "STRING",
    "list": "ARRAY",
    "dict": "OBJECT",
    "int": "INTEGER",
    "float": "NUMBER",
    "bool": "BOOLEAN",
}


# --- _ensure_json_quoted (inspired by outlines dsl._ensure_json_quoted) ---
# In JSON every object key must be a double-quoted string.  When generating
# constrained output (regex / EBNF), non-string key types (int, float, bool)
# must still produce quoted strings.  This helper wraps bare type-patterns in
# literal quote characters so the generated grammar always emits valid JSON.

_SELF_QUOTED_RULES = {"STRING"}  # STRING already includes its own quotes


def _ensure_json_quoted_rule(rule_name: str, quote: bool = False) -> str:
    """Return *rule_name*, optionally wrapping it in literal quotes.

    When *quote* is True the returned fragment matches ``"`` + rule + ``"`` so
    that even numeric / boolean types produce a quoted JSON key.  STRING is
    excluded because its own definition already includes the surrounding
    quotes.
    """
    if not quote or rule_name in _SELF_QUOTED_RULES:
        return rule_name
    return f'QUOTED_{rule_name}'


def _quoted_rule_declarations() -> list[str]:
    """EBNF rules that wrap primitive types in literal double-quote chars."""
    quoted = []
    for rule in ("INTEGER", "NUMBER", "BOOLEAN"):
        quoted.append(f'QUOTED_{rule} ::= "\\"" {rule} "\\""')
    return quoted


def compile_json_cfg(fields: Iterable[FieldSpec]) -> str:
    """Compile a field contract into portable EBNF for constrained decoders.

    The grammar deliberately accepts JSON member ordering variations. Required
    fields and exact-key enforcement remain deterministic post-parse checks in
    :func:`validate_cfg_contract`, which lets callers use it with any decoder
    that supports EBNF/CFG guidance without trusting the model's own claims.
    """
    specs = list(fields)
    if not specs:
        raise ValueError("CFG requires at least one declared field")
    members = " | ".join(f"{spec.name}_member" for spec in specs)
    lines = [
        'root ::= "{" ws members ws "}"',
        'members ::= member (ws "," ws member)*',
        f"member ::= {members}",
        'ws ::= [ \\t\\n\\r]*',
        'STRING ::= JSON_STRING',
        'ARRAY ::= JSON_ARRAY',
        'OBJECT ::= JSON_OBJECT',
        'INTEGER ::= JSON_INTEGER',
        'NUMBER ::= JSON_NUMBER',
        'BOOLEAN ::= "true" | "false"',
    ]
    for spec in specs:
        value_rule = _CFG_VALUE_RULES.get(spec.type, "JSON_VALUE")
        lines.append(f'{spec.name}_member ::= \'"{spec.name}"\' ws ":" ws {value_rule}')
    # --- dict-key quoting: emit QUOTED_* rules so non-string keys are valid JSON ---
    lines.extend(_quoted_rule_declarations())
    return "\n".join(lines)


def build_cfg_prompt(fields: Iterable[FieldSpec]) -> str:
    """Return a decoder-agnostic prompt fragment paired with ``compile_json_cfg``."""
    return "Return exactly one JSON object matching this CFG:\n" + compile_json_cfg(fields)


def validate_cfg_contract(text: str, fields: Iterable[FieldSpec]) -> ContractResult:
    """Validate JSON against its contract and reject undeclared members."""
    specs = list(fields)
    result = validate_contract(text, specs)
    if not result.data:
        return result
    declared = {spec.name for spec in specs}
    issues = list(result.issues)
    issues.extend(ValidationIssue(name, "undeclared field") for name in result.data if name not in declared)
    return ContractResult(not issues, result.data, issues)


def article_plan_contract() -> List[FieldSpec]:
    return [
        FieldSpec("title", "str", True, 4),
        FieldSpec("hook", "str", True, 12),
        FieldSpec("outline", "list", True),
        FieldSpec("evidence", "list", False),
        FieldSpec("risk_notes", "list", False),
    ]
