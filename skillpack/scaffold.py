"""Create a new skill folder with a SKILL.md template that already passes `skillpack validate`."""
from __future__ import annotations

from pathlib import Path

from .validate import KEBAB

TEMPLATE = """---
name: {name}
description: {description}
when_to_use: Use when the user asks to {name_words}.
license: MIT
---

# {title}

## Steps

1. Read the files the user mentions.
2. Do the task step by step.
3. Report what you changed and how to check it.

## Rules

- Never invent facts that are not in the user's files.
"""


def new_skill(plugin_root: Path, name: str, description: str) -> Path:
    if not KEBAB.match(name):
        raise ValueError("skill name must be lowercase words separated by hyphens, e.g. lab-record")
    if len(description.split()) < 8:
        raise ValueError("write a description of at least 8 words: what it does and when to use it")
    folder = Path(plugin_root) / "skills" / name
    if folder.exists():
        raise FileExistsError(f"{folder} already exists")
    folder.mkdir(parents=True)
    f = folder / "SKILL.md"
    f.write_text(TEMPLATE.format(name=name, description=description, name_words=name.replace("-", " "),
                                 title=name.replace("-", " ").title()), encoding="utf-8")
    return f
