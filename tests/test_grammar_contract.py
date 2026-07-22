from modules.structured_output.grammar_contract import validate_contract, article_plan_contract

def test_validate_contract_accepts_json():
    text='{"title":"好标题内容","hook":"这是一个足够长的开头钩子","outline":["a"]}'
    result=validate_contract(text, article_plan_contract())
    assert result.ok

def test_validate_contract_reports_missing_field():
    result=validate_contract('{"title":"短"}', article_plan_contract())
    assert not result.ok
    assert any(i.field == 'hook' for i in result.issues)


# --- dict-key quoting tests (inspired by outlines dsl._ensure_json_quoted) ---

from modules.structured_output.grammar_contract import (
    _ensure_json_quoted_rule,
    _quoted_rule_declarations,
    compile_json_cfg,
    FieldSpec,
)


def test_ensure_json_quoted_rule_passes_through_string():
    """STRING rule should NOT be wrapped (it already includes its own quotes)."""
    assert _ensure_json_quoted_rule("STRING", quote=True) == "STRING"


def test_ensure_json_quoted_rule_wraps_non_string():
    """INTEGER/NUMBER/BOOLEAN should become QUOTED_* when quote=True."""
    assert _ensure_json_quoted_rule("INTEGER", quote=True) == "QUOTED_INTEGER"
    assert _ensure_json_quoted_rule("NUMBER", quote=True) == "QUOTED_NUMBER"
    assert _ensure_json_quoted_rule("BOOLEAN", quote=True) == "QUOTED_BOOLEAN"


def test_ensure_json_quoted_rule_no_quote():
    """When quote=False the rule name is returned unchanged."""
    assert _ensure_json_quoted_rule("INTEGER", quote=False) == "INTEGER"


def test_quoted_rule_declarations():
    """QUOTED_* EBNF rules wrap primitives in literal double-quote chars."""
    decls = _quoted_rule_declarations()
    assert len(decls) == 3
    assert all("QUOTED_" in d for d in decls)
    # Each declaration should reference the base rule
    assert any("INTEGER" in d for d in decls)
    assert any("NUMBER" in d for d in decls)
    assert any("BOOLEAN" in d for d in decls)


def test_compile_json_cfg_includes_quoted_rules():
    """compile_json_cfg should emit QUOTED_* declarations for dict-key safety."""
    fields = [
        FieldSpec("name", "str", True),
        FieldSpec("count", "int", False),
        FieldSpec("active", "bool", False),
    ]
    cfg = compile_json_cfg(fields)
    assert "QUOTED_INTEGER" in cfg
    assert "QUOTED_BOOLEAN" in cfg
    # STRING should NOT have a QUOTED_ variant
    assert "QUOTED_STRING" not in cfg
