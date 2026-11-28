import importlib.util
import json
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins" / "campus-dev-skills"


@pytest.fixture(autouse=True)
def _no_color(monkeypatch):
    monkeypatch.delenv("FORCE_COLOR", raising=False)
    monkeypatch.setenv("NO_COLOR", "1")


@pytest.fixture
def plugin_copy(tmp_path):
    """A writable copy of the real plugin so tests can break it on purpose."""
    dst = tmp_path / "campus-dev-skills"
    shutil.copytree(PLUGIN, dst)
    return dst


@pytest.fixture
def make_plugin(tmp_path):
    def _make(manifest=None, skills=None, agents=None, name="demo"):
        root = tmp_path / name
        (root / ".claude-plugin").mkdir(parents=True)
        (root / ".claude-plugin" / "plugin.json").write_text(json.dumps(
            manifest if manifest is not None else
            {"name": name, "version": "1.0.0", "description": "Demo plugin", "author": {"name": "Test"}}))
        for folder, text in (skills or {}).items():
            (root / "skills" / folder).mkdir(parents=True)
            (root / "skills" / folder / "SKILL.md").write_text(text)
        for fname, text in (agents or {}).items():
            (root / "agents").mkdir(exist_ok=True)
            (root / "agents" / fname).write_text(text)
        return root
    return _make


def load_script(rel):
    path = PLUGIN / rel
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod
