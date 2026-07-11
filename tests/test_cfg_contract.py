from modules.structured_output.grammar_contract import (
    FieldSpec,
    compile_json_cfg,
    validate_cfg_contract,
)


def test_compiled_cfg_exposes_required_json_members_and_types():
    grammar = compile_json_cfg([FieldSpec("title", "str"), FieldSpec("outline", "list")])
    assert '"title"' in grammar
    assert '"outline"' in grammar
    assert "STRING" in grammar
    assert "ARRAY" in grammar


def test_cfg_contract_rejects_extra_keys_and_accepts_the_declared_language():
    fields = [FieldSpec("title", "str"), FieldSpec("outline", "list")]
    accepted = validate_cfg_contract('{"title":"A title","outline":["one"]}', fields)
    rejected = validate_cfg_contract('{"title":"A title","outline":[],"debug":true}', fields)
    assert accepted.ok
    assert not rejected.ok
    assert any(issue.field == "debug" for issue in rejected.issues)
