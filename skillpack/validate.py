"""Static checks for a Claude Code plugin, its skills and agents, and a marketplace catalogue.

These checks mirror the rules in the Claude Code docs (skills frontmatter reference, plugin manifest
reference, marketplace format). They run offline in milliseconds, so you can gate CI on them.
`claude plugin validate` remains the authoritative check; this tool adds skill-level advice on top.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from .frontmatter import as_bool
from .model import LISTING_CAP, Plugin, load_plugin, read_json

KEBAB = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SEMVER = re.compile(r"^\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?$")
RESERVED_PREFIXES = ("claude-", "anthropic-", "anthropics-", "cc-plugin-")

SKILL_FIELDS = {
    "name", "description", "when_to_use", "argument-hint", "arguments", "disable-model-invocation",
    "user-invocable", "allowed-tools", "disallowed-tools", "model", "effort", "context", "agent",
    "background", "hooks", "paths", "shell", "metadata", "license", "compatibility",
}
BOOL_FIELDS = {"disable-model-invocation", "user-invocable", "background"}
EFFORT = {"low", "medium", "high", "xhigh", "max"}
MANIFEST_FIELDS = {
    "$schema", "name", "displayName", "version", "description", "author", "homepage", "repository",
    "license", "keywords", "metadata", "icon", "documentationUrl", "supportUrl", "privacyPolicyUrl",
    "termsOfServiceUrl", "defaultEnabled", "commands", "agents", "skills", "hooks", "mcpServers",
    "lspServers", "outputStyles", "workflows", "experimental", "userConfig", "channels", "dependencies",
}
LINK = re.compile(r"\]\(([^)\s#]+)(?:#[^)]*)?\)")
SKILL_DIR_REF = re.compile(r"\$\{CLAUDE_SKILL_DIR\}/([\w./-]+)")
PLUGIN_ROOT_REF = re.compile(r"\$\{CLAUDE_PLUGIN_ROOT\}/([\w./-]+)")


@dataclass(frozen=True)
class Issue:
    level: str  # "error" | "warning"
    where: str
    message: str

    def __str__(self) -> str:
        return f"{self.level.upper():7} {self.where}: {self.message}"


def _e(where, msg):
    return Issue("error", where, msg)


def _w(where, msg):
    return Issue("warning", where, msg)


def check_manifest(plugin: Plugin) -> list[Issue]:
    where = ".claude-plugin/plugin.json"
    if plugin.manifest_error:
        return [_e(where, plugin.manifest_error)]
    m = plugin.manifest or {}
    out: list[Issue] = []
    name = m.get("name")
    if not name:
        out.append(_e(where, "'name' is required"))
    elif not isinstance(name, str) or " " in name:
        out.append(_e(where, "'name' must be a string without spaces"))
    else:
        if name.startswith(RESERVED_PREFIXES):
            out.append(_e(where, f"name '{name}' uses a reserved prefix ({', '.join(RESERVED_PREFIXES)})"))
        if not KEBAB.match(name):
            out.append(_w(where, f"name '{name}' should be kebab-case"))
    for key in ("version", "description", "author"):
        if key not in m:
            out.append(_w(where, f"missing '{key}'"))
    if "version" in m and not SEMVER.match(str(m["version"])):
        out.append(_w(where, f"version '{m['version']}' is not semantic (x.y.z)"))
    author = m.get("author")
    if author is not None and not (isinstance(author, dict) and author.get("name")):
        out.append(_e(where, "'author' must be an object with a 'name'"))
    if "keywords" in m and not (isinstance(m["keywords"], list) and all(isinstance(k, str) for k in m["keywords"])):
        out.append(_e(where, "'keywords' must be a list of strings"))
    for key in sorted(set(m) - MANIFEST_FIELDS):
        out.append(_w(where, f"unknown field '{key}' is stripped by Claude Code"))
    return out


def check_skill(plugin: Plugin, skill) -> list[Issue]:
    where = f"skills/{skill.folder}/SKILL.md"
    p = skill.parsed
    out: list[Issue] = []
    if p.error:
        return [_e(where, p.error)]
    if not p.has_frontmatter:
        out.append(_w(where, "no YAML frontmatter; Claude uses the first body line as the description"))
    meta = p.meta
    for key in sorted(set(meta) - SKILL_FIELDS):
        hint = " (did you mean 'when_to_use'?)" if key in {"when-to-use", "whenToUse", "when_to_use:"} else ""
        out.append(_w(where, f"unknown field '{key}' is ignored by Claude Code{hint}"))
    if "name" in meta:
        n = str(meta["name"])
        if not KEBAB.match(n):
            out.append(_e(where, f"name '{n}' must be lowercase words separated by hyphens"))
        elif n != skill.folder:
            out.append(_w(where, f"name '{n}' differs from folder '{skill.folder}'; users may type the wrong command"))
    if not meta.get("description"):
        out.append(_w(where, "add a 'description' so Claude knows when to load this skill"))
    else:
        d = str(meta["description"])
        if len(d.split()) < 8:
            out.append(_w(where, "description is very short; include what it does and when to use it"))
    full = len(skill.description) + (1 + len(skill.when_to_use) if skill.when_to_use else 0)
    if full > LISTING_CAP:
        out.append(_w(where, f"description + when_to_use is {full} chars; the listing truncates at {LISTING_CAP}"))
    for key in BOOL_FIELDS & set(meta):
        if as_bool(meta[key]) is None:
            out.append(_e(where, f"'{key}' must be true/false (got {meta[key]!r})"))
    if "effort" in meta and str(meta["effort"]) not in EFFORT:
        out.append(_e(where, f"effort must be one of {sorted(EFFORT)}"))
    if "context" in meta and str(meta["context"]) != "fork":
        out.append(_e(where, "context only accepts 'fork'"))
    if "agent" in meta and meta.get("context") != "fork":
        out.append(_w(where, "'agent' only applies when context: fork is set"))
    if "shell" in meta and str(meta["shell"]) not in {"bash", "powershell"}:
        out.append(_e(where, "shell must be 'bash' or 'powershell'"))
    if not as_bool(meta.get("user-invocable"), True) and as_bool(meta.get("disable-model-invocation"), False):
        out.append(_e(where, "skill can never run: user-invocable is false and disable-model-invocation is true"))
    if not skill.body.strip():
        out.append(_e(where, "skill body is empty; add the instructions Claude should follow"))
    sdir = skill.path.parent
    text = skill.body + "\n" + str(meta.get("allowed-tools", ""))
    for rel in sorted(set(LINK.findall(skill.body))):
        if "://" in rel or rel.startswith("mailto:"):
            continue
        if not (sdir / rel).exists():
            out.append(_e(where, f"linked file '{rel}' does not exist"))
    for rel in sorted(set(SKILL_DIR_REF.findall(text))):
        if not (sdir / rel.rstrip(".")).exists():
            out.append(_e(where, f"${{CLAUDE_SKILL_DIR}}/{rel} does not exist"))
    for rel in sorted(set(PLUGIN_ROOT_REF.findall(text))):
        if not (plugin.root / rel.rstrip(".")).exists():
            out.append(_e(where, f"${{CLAUDE_PLUGIN_ROOT}}/{rel} does not exist"))
    return out


def check_agent(agent) -> list[Issue]:
    where = f"agents/{agent.path.name}"
    if agent.parsed.error:
        return [_e(where, agent.parsed.error)]
    out = []
    if not agent.parsed.meta.get("name"):
        out.append(_e(where, "agent needs a 'name' in its frontmatter"))
    if not agent.parsed.meta.get("description"):
        out.append(_e(where, "agent needs a 'description' that says when to delegate to it"))
    if not agent.parsed.body.strip():
        out.append(_e(where, "agent body (its system prompt) is empty"))
    return out


def validate_plugin(root: str | Path) -> list[Issue]:
    plugin = load_plugin(root)
    out = check_manifest(plugin)
    if not plugin.skills and not plugin.agents and not (Path(root) / ".mcp.json").exists() \
            and not (Path(root) / "hooks" / "hooks.json").exists():
        out.append(_w("plugin", "plugin has no skills, agents, hooks or MCP servers"))
    for d in plugin.skill_dirs_without_file:
        out.append(_e(f"skills/{d}", "folder has no SKILL.md"))
    seen: dict[str, str] = {}
    for s in plugin.skills:
        out += check_skill(plugin, s)
        if s.name in seen:
            out.append(_e(f"skills/{s.folder}/SKILL.md", f"duplicate skill name '{s.name}' (also in skills/{seen[s.name]})"))
        seen.setdefault(s.name, s.folder)
    for a in plugin.agents:
        out += check_agent(a)
    return out


def validate_marketplace(repo_root: str | Path) -> list[Issue]:
    repo_root = Path(repo_root)
    where = ".claude-plugin/marketplace.json"
    data, err = read_json(repo_root / ".claude-plugin" / "marketplace.json")
    if err:
        return [_e(where, err)]
    out: list[Issue] = []
    name = data.get("name")
    if not name or not KEBAB.match(str(name)):
        out.append(_e(where, "'name' is required and must be kebab-case"))
    if not (isinstance(data.get("owner"), dict) and data["owner"].get("name")):
        out.append(_e(where, "'owner' must be an object with a 'name'"))
    plugins = data.get("plugins")
    if not isinstance(plugins, list) or not plugins:
        return out + [_e(where, "'plugins' must be a non-empty list")]
    names = set()
    for i, entry in enumerate(plugins):
        w = f"{where} plugins[{i}]"
        if not isinstance(entry, dict) or not entry.get("name") or not entry.get("source"):
            out.append(_e(w, "each plugin needs 'name' and 'source'"))
            continue
        if entry["name"] in names:
            out.append(_e(w, f"duplicate plugin name '{entry['name']}'"))
        names.add(entry["name"])
        src = entry["source"]
        if isinstance(src, str):
            if not src.startswith("./"):
                out.append(_e(w, "a local source path must start with './'"))
                continue
            proot = (repo_root / src).resolve()
            if repo_root.resolve() not in proot.parents and proot != repo_root.resolve():
                out.append(_e(w, "source escapes the marketplace repository"))
                continue
            manifest, merr = read_json(proot / ".claude-plugin" / "plugin.json")
            if merr:
                out.append(_e(w, f"source {src}: {merr}"))
            elif manifest.get("name") != entry["name"]:
                out.append(_e(w, f"name '{entry['name']}' does not match plugin.json name '{manifest.get('name')}'"))
        elif not (isinstance(src, dict) and src.get("source")):
            out.append(_e(w, "'source' must be './path' or an object with a 'source' type"))
    return out


def local_plugin_roots(repo_root: str | Path) -> list[Path]:
    data, err = read_json(Path(repo_root) / ".claude-plugin" / "marketplace.json")
    if err:
        return []
    return [(Path(repo_root) / e["source"]) for e in data.get("plugins", [])
            if isinstance(e, dict) and isinstance(e.get("source"), str) and e["source"].startswith("./")]


def summarize(issues: list[Issue]) -> tuple[int, int]:
    return sum(i.level == "error" for i in issues), sum(i.level == "warning" for i in issues)
