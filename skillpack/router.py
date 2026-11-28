"""Pick which skill a user prompt should trigger, using only each skill's description.

Claude decides whether to load a skill from its name, description and when_to_use. A skill with a vague
description is never picked; two skills with overlapping descriptions get confused. This module gives you
two offline-friendly routers to test that:

* KeywordRouter: deterministic BM25 over the listing text. Free, instant, perfect for CI.
* OllamaRouter: asks a local model (for example qwen3 or llama3.2 via Ollama) to choose, closer to how a
  real model reads the listing. Optional; tests mock it.
"""
from __future__ import annotations

import json
import math
import re
import urllib.request
from collections import Counter
from dataclasses import dataclass

from .model import Plugin

STOP = set("""a an and are as at be but by can do does for from how i if in into is it its me my of on or our
please should so that the their them then there these this to up use used uses using was we what when where
which who will with would you your about any some all just also want need help write make get give tell
show let lets im ive dont""".split())

SYNONYMS = {
    "viva": ["viva", "examiner", "defence", "defense", "oral"],
    "examiner": ["viva"],
    "report": ["report", "synopsis", "documentation", "chapter"],
    "synopsis": ["report"],
    "readme": ["readme", "documentation"],
    "unittest": ["test", "pytest"],
    "commit": ["commit", "git"],
}


def stem(w: str) -> str:
    for suf in ("ing", "ies", "es", "ed", "s"):
        if len(w) > 4 and w.endswith(suf):
            return w[: -len(suf)] + ("y" if suf == "ies" else "")
    return w


def tokenize(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9]+", text.lower().replace("-", " "))
    out = []
    for w in words:
        if w in STOP or len(w) < 2:
            continue
        out.append(stem(w))
        out += [stem(s) for s in SYNONYMS.get(w, []) if s != w]
    return out


@dataclass
class Decision:
    skill: str | None
    score: float
    scores: dict
    reason: str = "keywords"


class KeywordRouter:
    def __init__(self, plugin: Plugin, threshold: float = 2.0, k1: float = 1.2, b: float = 0.75):
        self.plugin = plugin
        self.threshold = threshold
        self.k1, self.b = k1, b
        self.skills = [s for s in plugin.skills]
        self.docs = {s.name: tokenize(s.name.replace("-", " ") + " " + s.name.replace("-", " ") + " " + s.listing_text)
                     for s in self.skills if s.model_invocable}
        self.avg = (sum(len(d) for d in self.docs.values()) / len(self.docs)) if self.docs else 1.0
        df = Counter(t for d in self.docs.values() for t in set(d))
        n = max(len(self.docs), 1)
        self.idf = {t: math.log(1 + (n - c + 0.5) / (c + 0.5)) for t, c in df.items()}

    def explicit(self, prompt: str) -> str | None:
        m = re.match(r"\s*/(?:([\w-]+):)?([\w-]+)", prompt)
        if not m:
            return None
        plugin_part, name = m.groups()
        if plugin_part and plugin_part != self.plugin.name:
            return None
        for s in self.skills:
            if s.name == name and s.user_invocable:
                return s.name
        return None

    def route(self, prompt: str) -> Decision:
        named = self.explicit(prompt)
        if named:
            return Decision(named, float("inf"), {}, "slash command")
        q = Counter(tokenize(prompt))
        scores = {}
        for name, doc in self.docs.items():
            tf = Counter(doc)
            s = 0.0
            for t in q:
                if t in tf:
                    f = tf[t]
                    s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * len(doc) / self.avg))
            scores[name] = round(s, 3)
        if not scores:
            return Decision(None, 0.0, scores)
        best = max(scores, key=scores.get)
        if scores[best] < self.threshold:
            return Decision(None, scores[best], scores, "below threshold")
        return Decision(best, scores[best], scores)


class OllamaRouter:
    """Ask a local Ollama model to choose a skill from the listing. Needs `ollama serve` running."""

    def __init__(self, plugin: Plugin, model: str = "qwen3:4b", host: str = "http://localhost:11434", timeout: int = 60):
        self.plugin, self.model, self.host, self.timeout = plugin, model, host.rstrip("/"), timeout
        self.choices = {s.name: s.listing_text for s in plugin.skills if s.model_invocable}

    def prompt_for(self, user_prompt: str) -> str:
        listing = "\n".join(f"- {n}: {d}" for n, d in self.choices.items())
        return ("You decide which skill, if any, to load for a user's message. Skills:\n" + listing +
                "\n\nReply with JSON only: {\"skill\": \"<name>\"} or {\"skill\": null} if none fits.\n\nMessage: " + user_prompt)

    def route(self, prompt: str) -> Decision:
        body = json.dumps({"model": self.model, "stream": False, "format": "json", "options": {"temperature": 0},
                           "messages": [{"role": "user", "content": self.prompt_for(prompt)}]}).encode()
        req = urllib.request.Request(self.host + "/api/chat", data=body, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            reply = json.loads(r.read().decode())
        content = reply.get("message", {}).get("content", "")
        try:
            choice = json.loads(content).get("skill")
        except (json.JSONDecodeError, AttributeError):
            choice = None
        if choice not in self.choices:
            choice = None
        return Decision(choice, 1.0 if choice else 0.0, {}, f"ollama:{self.model}")
