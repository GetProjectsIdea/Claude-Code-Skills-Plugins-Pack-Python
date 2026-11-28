"""Load a plugin folder (manifest, skills, agents) and a marketplace catalogue into simple objects."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from .frontmatter import Parsed, as_bool, parse

LISTING_CAP = 1536  # description + when_to_use are truncated at this many characters in the skill listing


@dataclass
class Skill:
    folder: str
    path: Path
    parsed: Parsed

    @property
    def meta(self) -> dict:
        return self.parsed.meta

    @property
    def body(self) -> str:
        return self.parsed.body

    @property
    def name(self) -> str:
        n = self.meta.get("name")
        return str(n) if n else self.folder

    @property
    def description(self) -> str:
        d = self.meta.get("description")
        if d:
            return " ".join(str(d).split())
        for line in self.body.splitlines():  # Claude Code falls back to the first non-empty body line
            if line.strip():
                return line.strip().lstrip("# ").strip()
        return ""

    @property
    def when_to_use(self) -> str:
        return " ".join(str(self.meta.get("when_to_use") or "").split())

    @property
    def listing_text(self) -> str:
        text = self.description + (" " + self.when_to_use if self.when_to_use else "")
        return text[:LISTING_CAP]

    @property
    def model_invocable(self) -> bool:
        return not as_bool(self.meta.get("disable-model-invocation"), False)

    @property
    def user_invocable(self) -> bool:
        return bool(as_bool(self.meta.get("user-invocable"), True))


@dataclass
class Agent:
    path: Path
    parsed: Parsed

    @property
    def name(self) -> str:
        return str(self.parsed.meta.get("name") or self.path.stem)

    @property
    def description(self) -> str:
        return " ".join(str(self.parsed.meta.get("description") or "").split())


@dataclass
class Plugin:
    root: Path
    manifest: dict | None
    manifest_error: str | None
    skills: list[Skill] = field(default_factory=list)
    agents: list[Agent] = field(default_factory=list)
    skill_dirs_without_file: list[str] = field(default_factory=list)

    @property
    def name(self) -> str:
        return str((self.manifest or {}).get("name") or self.root.name)

    @property
    def version(self) -> str:
        return str((self.manifest or {}).get("version") or "0.0.0")

    def skill(self, name: str) -> Skill:
        for s in self.skills:
            if s.name == name:
                return s
        raise KeyError(name)


def read_json(path: Path) -> tuple[dict | None, str | None]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None, f"{path.name} not found"
    except json.JSONDecodeError as exc:
        return None, f"invalid JSON in {path.name}: line {exc.lineno}: {exc.msg}"
    if not isinstance(data, dict):
        return None, f"{path.name} must contain a JSON object"
    return data, None


def manifest_path(root: Path) -> Path:
    p = root / ".claude-plugin" / "plugin.json"
    return p if p.exists() or not (root / "plugin.json").exists() else root / "plugin.json"


def load_plugin(root: str | Path) -> Plugin:
    root = Path(root)
    manifest, err = read_json(manifest_path(root))
    plugin = Plugin(root=root, manifest=manifest, manifest_error=err)
    skills_dir = root / "skills"
    if skills_dir.is_dir():
        for d in sorted(p for p in skills_dir.iterdir() if p.is_dir()):
            f = d / "SKILL.md"
            if f.exists():
                plugin.skills.append(Skill(d.name, f, parse(f.read_text(encoding="utf-8"))))
            else:
                plugin.skill_dirs_without_file.append(d.name)
    agents_dir = root / "agents"
    if agents_dir.is_dir():
        for f in sorted(agents_dir.glob("*.md")):
            plugin.agents.append(Agent(f, parse(f.read_text(encoding="utf-8"))))
    return plugin


def load_skills_dir(path: str | Path) -> Plugin:
    """Treat a plain folder of skills (like ~/.claude/skills) as a manifest-less plugin."""
    path = Path(path)
    plugin = Plugin(root=path, manifest={"name": path.name}, manifest_error=None)
    for d in sorted(p for p in path.iterdir() if p.is_dir()):
        f = d / "SKILL.md"
        if f.exists():
            plugin.skills.append(Skill(d.name, f, parse(f.read_text(encoding="utf-8"))))
    return plugin
