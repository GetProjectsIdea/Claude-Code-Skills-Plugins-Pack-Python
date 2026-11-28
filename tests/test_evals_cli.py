import json
import zipfile

import pytest
from conftest import PLUGIN, ROOT

from skillpack.cli import main
from skillpack.evals import load_cases, run, run_file
from skillpack.model import load_plugin
from skillpack.router import KeywordRouter


def test_shipped_trigger_suite_passes_threshold():
    rep = run_file(ROOT / "evals" / "triggers.yaml", KeywordRouter)
    assert rep.passed and rep.accuracy >= 0.9 and rep.false_triggers == 0
    assert rep.per_skill["viva-prep"]["recall"] == 1.0


def test_load_cases_resolves_plugin_relative_to_yaml(tmp_path):
    f = tmp_path / "evals" / "t.yaml"
    f.parent.mkdir()
    f.write_text("plugin: ../p\ncases:\n  - prompt: hi\n    expect: none\n")
    data = load_cases(f)
    assert data["plugin"] == str((tmp_path / "p").resolve()) and data["threshold"] == 0.9


@pytest.mark.parametrize("text", ["cases: []\n", "cases:\n  - prompt: hi\n", "- just a list\n"])
def test_load_cases_rejects_bad_files(tmp_path, text):
    f = tmp_path / "bad.yaml"
    f.write_text(text)
    with pytest.raises(ValueError):
        load_cases(f)


def test_run_reports_failures_and_false_triggers():
    plugin = load_plugin(PLUGIN)
    cases = [{"prompt": "Write pytest unit tests for utils.py", "expect": "readme-polish"},
             {"prompt": "Improve my README file sections", "expect": "none"}]
    rep = run(plugin, cases, KeywordRouter(plugin), threshold=0.5)
    assert rep.accuracy == 0 and not rep.passed and rep.false_triggers == 1
    assert len(rep.as_dict()["failures"]) == 2


def test_run_rejects_unknown_expected_skill():
    plugin = load_plugin(PLUGIN)
    with pytest.raises(ValueError, match="unknown skill"):
        run(plugin, [{"prompt": "x", "expect": "nope"}], KeywordRouter(plugin))


def test_cli_validate_repo_passes(capsys):
    assert main(["validate", str(ROOT), "--strict"]) == 0
    out = capsys.readouterr().out
    assert "Validation passed" in out and "campus-dev-skills v1.0.0: 5 skills, 1 agents" in out


def test_cli_validate_fails_on_broken_plugin(plugin_copy, capsys):
    (plugin_copy / "skills" / "viva-prep" / "SKILL.md").write_text("---\nname: Viva Prep\n---\n")
    assert main(["validate", str(plugin_copy)]) == 1
    assert "Validation failed" in capsys.readouterr().out


def test_cli_eval_json(capsys):
    assert main(["eval", str(ROOT / "evals" / "triggers.yaml"), "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["passed"] and data["cases"] >= 20


def test_cli_budget_limit(capsys):
    assert main(["budget", "--plugin", str(PLUGIN)]) == 0
    assert main(["budget", "--plugin", str(PLUGIN), "--max-always", "10"]) == 1
    assert "exceeds" in capsys.readouterr().out


def test_cli_list_shows_invocation_modes(capsys):
    main(["list", "--plugin", str(PLUGIN)])
    out = capsys.readouterr().out
    assert "/campus-dev-skills:commit-message" in out and "[/ only]" in out and "code-mentor" in out


def test_cli_install_project_scope_and_skip_existing(tmp_path, capsys):
    dest = tmp_path / ".claude" / "skills"
    assert main(["install", "--plugin", str(PLUGIN), "--dest", str(dest), "--skill", "viva-prep"]) == 0
    assert (dest / "viva-prep" / "scripts" / "viva_questions.py").exists()
    assert not (dest / "pytest-writer").exists()
    main(["install", "--plugin", str(PLUGIN), "--dest", str(dest), "--skill", "viva-prep"])
    assert "skipped" in capsys.readouterr().out


def test_cli_install_dry_run_copies_nothing(tmp_path):
    dest = tmp_path / "skills"
    assert main(["install", "--plugin", str(PLUGIN), "--dest", str(dest), "--dry-run"]) == 0
    assert not dest.exists()


def test_cli_install_unknown_skill_returns_2(tmp_path):
    assert main(["install", "--plugin", str(PLUGIN), "--dest", str(tmp_path), "--skill", "nope"]) == 2


def test_cli_pack_creates_zip_with_manifest(tmp_path):
    assert main(["pack", "--plugin", str(PLUGIN), "--out", str(tmp_path)]) == 0
    z = zipfile.ZipFile(tmp_path / "campus-dev-skills-1.0.0.zip")
    names = z.namelist()
    assert ".claude-plugin/plugin.json" in names and "skills/viva-prep/SKILL.md" in names
    assert not any("__pycache__" in n for n in names)


def test_cli_new_skill_scaffold_validates(plugin_copy):
    assert main(["new-skill", "lab-record", "--plugin", str(plugin_copy),
                 "--description", "Write a lab record entry with aim, procedure, code and output for a practical"]) == 0
    assert main(["validate", str(plugin_copy), "--strict"]) == 0
    assert main(["new-skill", "Bad Name", "--plugin", str(plugin_copy), "--description", "x " * 10]) == 2
