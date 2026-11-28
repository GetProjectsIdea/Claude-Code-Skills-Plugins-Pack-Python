import json

from conftest import ROOT, load_script

viva = load_script("skills/viva-prep/scripts/viva_questions.py")
readme = load_script("skills/readme-polish/scripts/readme_check.py")
EXAMPLE = ROOT / "examples" / "attendance-tracker"


def test_viva_bank_detects_stack_and_functions():
    bank = viva.build_bank(EXAMPLE)
    assert bank["project"] == "Attendance Tracker"
    assert bank["stack"] == ["CSV export", "Flask", "pytest", "SQLite"]
    assert bank["has_tests"] and bank["total"] == sum(len(v) for v in bank["groups"].values())
    assert any("mark_attendance()" in q for q in bank["groups"]["Design"])


def test_viva_bank_without_tests_asks_about_manual_testing(tmp_path):
    (tmp_path / "main.py").write_text("import pandas\n\ndef clean(df):\n    return df\n")
    bank = viva.build_bank(tmp_path)
    assert bank["groups"]["Testing"] == [viva.TESTING_NONE]
    assert bank["stack"] == ["pandas"] and bank["project"] == tmp_path.name


def test_viva_ignores_virtualenv_and_bad_syntax(tmp_path):
    (tmp_path / ".venv").mkdir()
    (tmp_path / ".venv" / "x.py").write_text("import torch\n")
    (tmp_path / "broken.py").write_text("def (:\n")
    assert viva.build_bank(tmp_path)["stack"] == []


def test_viva_cli_markdown_and_json(capsys):
    assert viva.main([str(EXAMPLE)]) == 0
    md = capsys.readouterr().out
    assert md.startswith("# Viva question bank: Attendance Tracker") and "## Future scope" in md
    assert viva.main([str(EXAMPLE), "--format", "json", "--max", "2"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert all(len(v) <= 2 for v in data["groups"].values())


def test_viva_cli_missing_folder_returns_2(tmp_path):
    assert viva.main([str(tmp_path / "nope")]) == 2


def test_readme_score_for_example_is_partial():
    r = readme.score((EXAMPLE / "README.md").read_text())
    assert r["score"] == 55 and r["max"] == 100
    assert {m["key"] for m in r["missing"]} == {"tech_stack", "install", "screenshot", "tests", "license"}


def test_readme_score_for_repo_readme_is_full():
    assert readme.score((ROOT / "README.md").read_text())["score"] == 100


def test_readme_cli_min_threshold(tmp_path, capsys):
    f = tmp_path / "README.md"
    f.write_text("# Tiny\n")
    assert readme.main([str(f), "--min", "50"]) == 1
    assert "README score: 10/100" in capsys.readouterr().out
    assert readme.main([str(tmp_path / "missing.md")]) == 2
