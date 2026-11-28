"""Estimate how much context a plugin costs on every turn versus only when a skill is used.

The Claude Code docs explain that the name and description of every skill and agent Claude can invoke
on its own sit in context on every turn, while the full body loads only when used. We approximate
tokens as characters / 4, which is close enough to compare skills and catch a bloated description.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from .model import Plugin


def tokens(text: str) -> int:
    return math.ceil(len(text) / 4) if text else 0


@dataclass
class Row:
    kind: str
    name: str
    always_on: int
    on_use: int
    auto: bool


def budget(plugin: Plugin) -> list[Row]:
    rows = []
    for s in plugin.skills:
        listing = f"{plugin.name}:{s.name}: {s.listing_text}"
        rows.append(Row("skill", s.name, tokens(listing) if s.model_invocable else 0, tokens(s.body), s.model_invocable))
    for a in plugin.agents:
        rows.append(Row("agent", a.name, tokens(f"{plugin.name}:{a.name}: {a.description}"), tokens(a.parsed.body), True))
    return rows


def totals(rows: list[Row]) -> tuple[int, int]:
    return sum(r.always_on for r in rows), sum(r.on_use for r in rows)
