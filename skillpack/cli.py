"""Command line interface: skillpack validate | list | budget | eval | install | pack | new-skill."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from . import __version__
from .budget import budget, totals
from .evals import run_file
from .installer import install_skills, pack, target_dir
from .model import load_plugin
from .router import KeywordRouter, OllamaRouter
from .scaffold import new_skill
from .validate import local_plugin_roots, summarize, validate_marketplace, validate_plugin

DEFAULT_PLUGIN = "plugins/campus-dev-skills"


def _color() -> bool:
    return bool(os.environ.get("FORCE_COLOR")) or (sys.stdout.isatty() and not os.environ.get("NO_COLOR"))


def c(text, code):
    return f"\033[{code}m{text}\033[0m" if _color() else str(text)


def ok(t):
    return c(t, "32")


def bad(t):
    return c(t, "31")


def warn(t):
    return c(t, "33")


def bold(t):
    return c(t, "1")


def cmd_validate(a) -> int:
    root = Path(a.path)
    roots, issues = [], []
    if (root / ".claude-plugin" / "marketplace.json").exists():
        mk = validate_marketplace(root)
        issues += mk
        print(f"{bold('marketplace')} {root / '.claude-plugin/marketplace.json'}: " +
              (ok("ok") if not mk else f"{len(mk)} issue(s)"))
        roots = local_plugin_roots(root)
    else:
        roots = [root]
    for r in roots:
        plugin = load_plugin(r)
        found = validate_plugin(r)
        issues += found
        print(f"{bold('plugin')} {plugin.name} v{plugin.version}: {len(plugin.skills)} skills, {len(plugin.agents)} agents")
        for s in plugin.skills:
            mine = [i for i in found if i.where.startswith(f"skills/{s.folder}/")]
            mark = bad("✘") if any(i.level == "error" for i in mine) else warn("!") if mine else ok("✔")
            print(f"  {mark} {s.name}")
        for ag in plugin.agents:
            mine = [i for i in found if i.where == f"agents/{ag.path.name}"]
            print(f"  {bad('✘') if mine else ok('✔')} agent {ag.name}")
    for i in issues:
        print("  " + (bad(str(i)) if i.level == "error" else warn(str(i))))
    errors, warnings = summarize(issues)
    failed = errors or (a.strict and warnings)
    print((bad("✘ Validation failed") if failed else ok("✔ Validation passed")) + f"  ({errors} errors, {warnings} warnings)")
    return 1 if failed else 0


def cmd_list(a) -> int:
    plugin = load_plugin(a.plugin)
    print(bold(f"{plugin.name} v{plugin.version}"))
    for s in plugin.skills:
        how = "auto + /" if s.model_invocable and s.user_invocable else "/ only" if s.user_invocable else "auto only"
        print(f"  /{plugin.name}:{s.name:<16} [{how}] {s.description[:80]}")
    for ag in plugin.agents:
        print(f"  @agent-{plugin.name}:{ag.name:<10} {ag.description[:80]}")
    return 0


def cmd_budget(a) -> int:
    plugin = load_plugin(a.plugin)
    rows = budget(plugin)
    print(bold(f"{'component':<24}{'every turn':>12}{'when used':>12}"))
    for r in rows:
        tag = "" if r.auto else c("  (manual only)", "2")
        print(f"{r.kind + ' ' + r.name:<24}{r.always_on:>9} tk{r.on_use:>9} tk{tag}")
    always, on_use = totals(rows)
    line = f"{'total':<24}{always:>9} tk{on_use:>9} tk"
    print(bold(line))
    if a.max_always is not None and always > a.max_always:
        print(bad(f"✘ always-on cost {always} tk exceeds --max-always {a.max_always}"))
        return 1
    print(ok(f"✔ always-on cost {always} tk") + (f" (limit {a.max_always})" if a.max_always is not None else ""))
    return 0


def cmd_eval(a) -> int:
    if a.backend == "ollama":
        factory = lambda p: OllamaRouter(p, model=a.model, host=a.host)  # noqa: E731
    else:
        factory = lambda p: KeywordRouter(p, threshold=a.min_score)  # noqa: E731
    rep = run_file(a.cases, factory, a.plugin)
    if a.json:
        print(json.dumps(rep.as_dict(), indent=2))
        return 0 if rep.passed else 1
    for r in rep.results:
        mark = ok("PASS") if r.passed else bad("FAIL")
        print(f"{mark}  {str(r.got or '-'):<15} {r.prompt[:68]}" + ("" if r.passed else warn(f"  (expected {r.expect or 'none'})")))
    print()
    print(bold(f"{'skill':<16}{'cases':>6}{'recall':>8}{'precision':>11}"))
    for name, m in rep.per_skill.items():
        rc = "-" if m["recall"] is None else f"{m['recall']:.2f}"
        pr = "-" if m["precision"] is None else f"{m['precision']:.2f}"
        print(f"{name:<16}{m['cases']:>6}{rc:>8}{pr:>11}")
    passed = sum(r.passed for r in rep.results)
    summary = f"accuracy {rep.accuracy:.0%} ({passed}/{len(rep.results)}), false triggers {rep.false_triggers}, threshold {rep.threshold:.0%}"
    print((ok("✔ ") if rep.passed else bad("✘ ")) + summary)
    return 0 if rep.passed else 1


def cmd_install(a) -> int:
    plugin = load_plugin(a.plugin)
    dest = Path(a.dest) if a.dest else target_dir(a.scope)
    rows = install_skills(plugin, dest, a.skill or None, force=a.force, dry_run=a.dry_run)
    for name, path, action in rows:
        print(f"  {action:<28} {name:<16} -> {path}")
    print(ok(f"✔ {sum(1 for r in rows if r[2] in ('installed', 'replaced'))} skill(s) installed") if not a.dry_run else "dry run: nothing copied")
    return 0


def cmd_pack(a) -> int:
    plugin = load_plugin(a.plugin)
    errors, _ = summarize(validate_plugin(a.plugin))
    if errors:
        print(bad(f"✘ fix {errors} validation error(s) before packing (run skillpack validate)"))
        return 1
    z = pack(plugin, Path(a.out))
    print(ok(f"✔ packed {z}"))
    return 0


def cmd_new(a) -> int:
    f = new_skill(Path(a.plugin), a.name, a.description)
    print(ok(f"✔ created {f}"))
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="skillpack", description="Validate, budget, evaluate and install Claude Code skill packs.")
    ap.add_argument("--version", action="version", version=f"skillpack {__version__}")
    sub = ap.add_subparsers(dest="cmd", required=True)

    v = sub.add_parser("validate", help="check a marketplace repo or a plugin folder")
    v.add_argument("path", nargs="?", default=".")
    v.add_argument("--strict", action="store_true", help="treat warnings as failures")
    v.set_defaults(func=cmd_validate)

    ls = sub.add_parser("list", help="list skills and agents with how they can be invoked")
    ls.add_argument("--plugin", default=DEFAULT_PLUGIN)
    ls.set_defaults(func=cmd_list)

    b = sub.add_parser("budget", help="estimate always-on vs on-use context tokens")
    b.add_argument("--plugin", default=DEFAULT_PLUGIN)
    b.add_argument("--max-always", type=int, default=None)
    b.set_defaults(func=cmd_budget)

    e = sub.add_parser("eval", help="run trigger evals from a YAML file")
    e.add_argument("cases", nargs="?", default="evals/triggers.yaml")
    e.add_argument("--plugin", default=None, help="override the plugin path in the YAML")
    e.add_argument("--backend", choices=["keyword", "ollama"], default="keyword")
    e.add_argument("--model", default="qwen3:4b")
    e.add_argument("--host", default="http://localhost:11434")
    e.add_argument("--min-score", type=float, default=2.0, help="keyword router: minimum BM25 score to trigger")
    e.add_argument("--json", action="store_true")
    e.set_defaults(func=cmd_eval)

    i = sub.add_parser("install", help="copy skills into ~/.claude/skills or ./.claude/skills")
    i.add_argument("--plugin", default=DEFAULT_PLUGIN)
    i.add_argument("--scope", choices=["user", "project"], default="project")
    i.add_argument("--dest", default=None, help="custom destination folder")
    i.add_argument("--skill", action="append", help="install only this skill (repeatable)")
    i.add_argument("--force", action="store_true")
    i.add_argument("--dry-run", action="store_true")
    i.set_defaults(func=cmd_install)

    p = sub.add_parser("pack", help="zip the plugin for sharing without a marketplace")
    p.add_argument("--plugin", default=DEFAULT_PLUGIN)
    p.add_argument("--out", default="dist")
    p.set_defaults(func=cmd_pack)

    n = sub.add_parser("new-skill", help="scaffold a new skill folder")
    n.add_argument("name")
    n.add_argument("--description", required=True)
    n.add_argument("--plugin", default=DEFAULT_PLUGIN)
    n.set_defaults(func=cmd_new)
    return ap


def main(argv: list[str] | None = None) -> int:
    a = build_parser().parse_args(argv)
    try:
        return a.func(a)
    except (ValueError, KeyError, FileExistsError, FileNotFoundError) as exc:
        print(bad(f"error: {exc}"), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
