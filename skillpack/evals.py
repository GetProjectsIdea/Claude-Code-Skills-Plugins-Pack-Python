"""Trigger evals: does each prompt load the skill you expect, and do unrelated prompts load nothing?

Cases live in a YAML file:

    plugin: ../plugins/campus-dev-skills   # relative to this YAML file
    threshold: 0.9          # minimum accuracy to pass
    cases:
      - prompt: "My viva is on Monday, what will the examiner ask?"
        expect: viva-prep
      - prompt: "What is the capital of France?"
        expect: none
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

from .model import Plugin, load_plugin


@dataclass
class CaseResult:
    prompt: str
    expect: str | None
    got: str | None
    score: float

    @property
    def passed(self) -> bool:
        return self.expect == self.got


@dataclass
class Report:
    results: list[CaseResult]
    threshold: float
    per_skill: dict = field(default_factory=dict)

    @property
    def accuracy(self) -> float:
        return sum(r.passed for r in self.results) / len(self.results) if self.results else 0.0

    @property
    def false_triggers(self) -> int:
        return sum(1 for r in self.results if r.expect is None and r.got is not None)

    @property
    def passed(self) -> bool:
        return bool(self.results) and self.accuracy >= self.threshold

    def as_dict(self) -> dict:
        return {"accuracy": round(self.accuracy, 4), "threshold": self.threshold, "passed": self.passed,
                "cases": len(self.results), "false_triggers": self.false_triggers, "per_skill": self.per_skill,
                "failures": [{"prompt": r.prompt, "expect": r.expect, "got": r.got} for r in self.results if not r.passed]}


def _norm(v) -> str | None:
    if v is None:
        return None
    s = str(v).strip()
    return None if s.lower() in {"", "none", "null", "-"} else s


def load_cases(path: str | Path) -> dict:
    path = Path(path)
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict) or not isinstance(data.get("cases"), list) or not data["cases"]:
        raise ValueError(f"{path}: expected a mapping with a non-empty 'cases' list")
    for i, c in enumerate(data["cases"]):
        if not isinstance(c, dict) or not c.get("prompt") or "expect" not in c:
            raise ValueError(f"{path}: case {i} needs 'prompt' and 'expect'")
    data.setdefault("threshold", 0.9)
    if data.get("plugin"):
        p = Path(data["plugin"])
        data["plugin"] = str(p if p.is_absolute() else (path.parent / p).resolve())
    return data


def run(plugin: Plugin, cases: list[dict], router, threshold: float = 0.9) -> Report:
    known = {s.name for s in plugin.skills}
    results = []
    for c in cases:
        exp = _norm(c["expect"])
        if exp is not None and exp not in known:
            raise ValueError(f"case expects unknown skill '{exp}' (known: {sorted(known)})")
        d = router.route(c["prompt"])
        results.append(CaseResult(c["prompt"], exp, d.skill, d.score))
    per = {}
    for name in sorted(known):
        tp = sum(1 for r in results if r.expect == name and r.got == name)
        fn = sum(1 for r in results if r.expect == name and r.got != name)
        fp = sum(1 for r in results if r.expect != name and r.got == name)
        per[name] = {"cases": tp + fn, "recall": round(tp / (tp + fn), 3) if tp + fn else None,
                     "precision": round(tp / (tp + fp), 3) if tp + fp else None}
    return Report(results, float(threshold), per)


def run_file(path: str | Path, router_factory, plugin_path: str | Path | None = None) -> Report:
    data = load_cases(path)
    plugin = load_plugin(plugin_path or data["plugin"])
    return run(plugin, data["cases"], router_factory(plugin), data["threshold"])
