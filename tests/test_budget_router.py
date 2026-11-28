import io
import json

import pytest
from conftest import PLUGIN

from skillpack.budget import budget, tokens, totals
from skillpack.model import load_plugin
from skillpack.router import KeywordRouter, OllamaRouter, stem, tokenize


@pytest.fixture(scope="module")
def plugin():
    return load_plugin(PLUGIN)


def test_tokens_rounds_up():
    assert tokens("") == 0 and tokens("abcd") == 1 and tokens("abcde") == 2


def test_manual_only_skill_costs_nothing_every_turn(plugin):
    rows = {r.name: r for r in budget(plugin)}
    assert rows["commit-message"].always_on == 0 and rows["commit-message"].on_use > 0
    always, on_use = totals(list(rows.values()))
    assert 0 < always < 600 < on_use


def test_stem_and_tokenize():
    assert stem("questions") == "question" and stem("testing") == "test"
    toks = tokenize("Prepare for my VIVA please")
    assert "viva" in toks and "examiner" in toks and "please" not in toks


@pytest.mark.parametrize("prompt,expected", [
    ("What will the external examiner ask in my viva?", "viva-prep"),
    ("Draft the abstract for my project report", "project-report"),
    ("Write pytest unit tests for utils.py", "pytest-writer"),
    ("Fix the missing sections in my README", "readme-polish"),
    ("What is the capital of France?", None),
])
def test_keyword_router_picks_expected_skill(plugin, prompt, expected):
    assert KeywordRouter(plugin).route(prompt).skill == expected


def test_router_never_auto_picks_manual_skill(plugin):
    assert KeywordRouter(plugin).route("write a conventional commit message for staged git changes").skill != "commit-message"


def test_slash_command_routes_directly(plugin):
    r = KeywordRouter(plugin)
    assert r.route("/campus-dev-skills:commit-message").skill == "commit-message"
    assert r.route("/viva-prep src").reason == "slash command"
    assert r.explicit("/other-plugin:viva-prep") is None


def test_threshold_controls_triggering(plugin):
    assert KeywordRouter(plugin, threshold=1000).route("Write pytest unit tests for utils.py").skill is None


class FakeResp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_ollama_router_parses_json_reply(plugin, monkeypatch):
    seen = {}

    def fake_urlopen(req, timeout):
        seen["body"] = json.loads(req.data)
        return FakeResp(json.dumps({"message": {"content": '{"skill": "viva-prep"}'}}).encode())

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    d = OllamaRouter(plugin, model="qwen3:4b").route("my viva is tomorrow")
    assert d.skill == "viva-prep" and d.reason == "ollama:qwen3:4b"
    assert "commit-message" not in seen["body"]["messages"][0]["content"]


@pytest.mark.parametrize("content", ['{"skill": "made-up"}', "not json", '{"skill": null}'])
def test_ollama_router_rejects_unknown_or_bad_replies(plugin, monkeypatch, content):
    monkeypatch.setattr("urllib.request.urlopen",
                        lambda req, timeout: FakeResp(json.dumps({"message": {"content": content}}).encode()))
    assert OllamaRouter(plugin).route("hello").skill is None
