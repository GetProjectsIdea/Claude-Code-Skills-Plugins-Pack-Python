"""Parse the YAML frontmatter at the top of SKILL.md and agent files."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

import yaml

_FM = re.compile(r"\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|\Z)(.*)\Z", re.S)


@dataclass
class Parsed:
    meta: dict = field(default_factory=dict)
    body: str = ""
    error: str | None = None
    has_frontmatter: bool = False


def parse(text: str) -> Parsed:
    """Split text into (frontmatter dict, markdown body). Never raises."""
    text = text.lstrip("\ufeff")
    m = _FM.match(text)
    if not m:
        return Parsed(body=text, has_frontmatter=False)
    raw, body = m.group(1), m.group(2)
    try:
        meta = yaml.safe_load(raw) if raw.strip() else {}
    except yaml.YAMLError as exc:
        first = str(exc).splitlines()[0]
        return Parsed(body=body, error=f"invalid YAML frontmatter: {first}", has_frontmatter=True)
    if meta is None:
        meta = {}
    if not isinstance(meta, dict):
        return Parsed(body=body, error="frontmatter must be a YAML mapping (key: value)", has_frontmatter=True)
    return Parsed(meta=meta, body=body, has_frontmatter=True)


def as_bool(value, default: bool = False) -> bool | None:
    """Claude Code booleans accept true/false/yes/no/on/off/1/0 in any case. Returns None if invalid."""
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    if isinstance(value, int) and value in (0, 1):
        return bool(value)
    s = str(value).strip().lower()
    if s in {"true", "yes", "on", "1"}:
        return True
    if s in {"false", "no", "off", "0"}:
        return False
    return None
