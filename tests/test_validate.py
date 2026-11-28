import json

import pytest
from conftest import ROOT

from skillpack.validate import summarize, validate_marketplace, validate_plugin

GOOD = "---\nname: {n}\ndescription: Explain a topic step by step with a small worked example for students\n---\nDo it.\n"


def msgs(issues, level=None):
    return [i.message for i in issues if level is None or i.level == level]


def test_shipped_marketplace_and_plugin_are_clean():
    assert validate_marketplace(ROOT) == []
    assert validate_plugin(ROOT / "plugins" / "campus-dev-skills") == []


@pytest.mark.parametrize("name", ["claude-helper", "anthropic-tools", "cc-plugin-x"])
def test_reserved_plugin_name_prefix_is_an_error(make_plugin, name):
    root = make_plugin({"name": name, "version": "1.0.0", "description": "d", "author": {"name": "a"}})
    assert any("reserved prefix" in m for m in msgs(validate_plugin(root), "error"))


def test_missing_manifest_name_is_an_error(make_plugin):
    root = make_plugin({"version": "1.0.0"})
    assert "'name' is required" in msgs(validate_plugin(root), "error")


def test_invalid_manifest_json_is_reported(make_plugin):
    root = make_plugin()
    (root / ".claude-plugin" / "plugin.json").write_text("{not json")
    assert any("invalid JSON" in m for m in msgs(validate_plugin(root), "error"))


def test_manifest_warnings_for_missing_version_and_unknown_field(make_plugin):
    root = make_plugin({"name": "demo", "description": "d", "author": {"name": "a"}, "colour": "red"},
                       skills={"explain": GOOD.format(n="explain")})
    w = msgs(validate_plugin(root), "warning")
    assert "missing 'version'" in w
    assert any("unknown field 'colour'" in m for m in w)


def test_unknown_skill_field_is_flagged_with_hint(make_plugin):
    root = make_plugin(skills={"explain": "---\ndescription: Explain a topic step by step for students please\nwhen-to-use: viva\n---\nbody"})
    w = msgs(validate_plugin(root), "warning")
    assert any("when-to-use" in m and "when_to_use" in m for m in w)


def test_skill_name_must_be_kebab_case(make_plugin):
    root = make_plugin(skills={"explain": GOOD.format(n="Explain_Topic")})
    assert any("lowercase words" in m for m in msgs(validate_plugin(root), "error"))


def test_name_folder_mismatch_is_a_warning(make_plugin):
    root = make_plugin(skills={"explain": GOOD.format(n="teach")})
    assert any("differs from folder" in m for m in msgs(validate_plugin(root), "warning"))


def test_short_or_missing_description_warns(make_plugin):
    root = make_plugin(skills={"a": "---\ndescription: Helps\n---\nx", "b": "---\nname: b\n---\nx"})
    w = msgs(validate_plugin(root), "warning")
    assert any("very short" in m for m in w) and any("add a 'description'" in m for m in w)


def test_bad_boolean_and_effort_values(make_plugin):
    root = make_plugin(skills={"a": "---\ndescription: Explain a topic step by step for the students\n"
                                    "disable-model-invocation: sometimes\neffort: turbo\n---\nx"})
    e = msgs(validate_plugin(root), "error")
    assert any("must be true/false" in m for m in e) and any("effort must be" in m for m in e)


def test_unreachable_skill_is_an_error(make_plugin):
    root = make_plugin(skills={"a": "---\ndescription: Explain a topic step by step for the students\n"
                                    "user-invocable: false\ndisable-model-invocation: true\n---\nx"})
    assert any("can never run" in m for m in msgs(validate_plugin(root), "error"))


def test_empty_body_and_missing_files_are_errors(make_plugin):
    root = make_plugin(skills={
        "a": "---\ndescription: Explain a topic step by step for the students\n---\n   \n",
        "b": "---\ndescription: Explain a topic step by step for the students\n---\nSee [guide](guide.md) and run "
             "`python3 ${CLAUDE_SKILL_DIR}/scripts/run.py`",
    })
    e = msgs(validate_plugin(root), "error")
    assert any("body is empty" in m for m in e)
    assert any("guide.md" in m for m in e) and any("scripts/run.py" in m for m in e)


def test_skill_folder_without_skill_md(make_plugin):
    root = make_plugin(skills={"ok": GOOD.format(n="ok")})
    (root / "skills" / "empty").mkdir()
    assert "folder has no SKILL.md" in msgs(validate_plugin(root), "error")


def test_agent_needs_name_and_description(make_plugin):
    root = make_plugin(agents={"helper.md": "---\nmodel: inherit\n---\nYou help."})
    e = msgs(validate_plugin(root), "error")
    assert any("'name'" in m for m in e) and any("'description'" in m for m in e)


def test_marketplace_name_mismatch_and_bad_source(tmp_path, make_plugin):
    make_plugin(name="real-name")
    mk = tmp_path / ".claude-plugin"
    mk.mkdir()
    (mk / "marketplace.json").write_text(json.dumps({"name": "shop", "owner": {"name": "me"}, "plugins": [
        {"name": "other-name", "source": "./real-name"},
        {"name": "x", "source": "plugins/x"},
    ]}))
    e = msgs(validate_marketplace(tmp_path), "error")
    assert any("does not match plugin.json" in m for m in e)
    assert any("must start with './'" in m for m in e)


def test_summarize_counts_levels(make_plugin):
    root = make_plugin({"name": "demo"})
    errors, warnings = summarize(validate_plugin(root))
    assert errors == 0 and warnings >= 3
