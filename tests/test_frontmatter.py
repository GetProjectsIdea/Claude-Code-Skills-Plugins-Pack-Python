import pytest

from skillpack.frontmatter import as_bool, parse


def test_parse_splits_meta_and_body():
    p = parse("---\nname: demo\ndescription: Does a thing\n---\n# Title\nBody\n")
    assert p.meta == {"name": "demo", "description": "Does a thing"}
    assert p.body.startswith("# Title")
    assert p.has_frontmatter and p.error is None


def test_parse_without_frontmatter_keeps_body():
    p = parse("# Just markdown\n")
    assert not p.has_frontmatter and p.meta == {} and p.body == "# Just markdown\n"


def test_parse_reports_invalid_yaml_without_raising():
    p = parse("---\nname: [unclosed\n---\nbody")
    assert p.error and p.error.startswith("invalid YAML")


def test_parse_rejects_non_mapping_frontmatter():
    assert "mapping" in parse("---\n- a\n- b\n---\nbody").error


def test_parse_handles_bom_and_crlf():
    p = parse("\ufeff---\r\nname: x\r\n---\r\nbody")
    assert p.meta["name"] == "x"


@pytest.mark.parametrize("value,expected", [
    (True, True), ("yes", True), ("ON", True), (1, True), ("1", True),
    (False, False), ("no", False), ("Off", False), (0, False), (None, False),
    ("maybe", None), (7, None),
])
def test_as_bool_accepts_claude_code_spellings(value, expected):
    assert as_bool(value) is expected
