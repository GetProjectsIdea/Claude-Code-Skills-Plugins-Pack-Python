"""Install skills as standalone skills (user or project scope) and pack a plugin into a zip."""
from __future__ import annotations

import shutil
import zipfile
from pathlib import Path

from .model import Plugin

IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store")


def target_dir(scope: str, project: Path | None = None, home: Path | None = None) -> Path:
    if scope == "user":
        return (home or Path.home()) / ".claude" / "skills"
    if scope == "project":
        return (project or Path.cwd()) / ".claude" / "skills"
    raise ValueError("scope must be 'user' or 'project'")


def install_skills(plugin: Plugin, dest: Path, names: list[str] | None = None, force: bool = False,
                   dry_run: bool = False) -> list[tuple[str, Path, str]]:
    """Copy skill folders into dest. Returns (skill, path, action) rows; action is installed/replaced/skipped/would-install."""
    chosen = [s for s in plugin.skills if not names or s.name in names or s.folder in names]
    missing = set(names or []) - {s.name for s in chosen} - {s.folder for s in chosen}
    if missing:
        raise KeyError(f"unknown skill(s): {', '.join(sorted(missing))}")
    rows = []
    for s in chosen:
        out = dest / s.folder
        exists = out.exists()
        if dry_run:
            rows.append((s.name, out, "would replace" if exists and force else "would skip" if exists else "would install"))
            continue
        if exists and not force:
            rows.append((s.name, out, "skipped (exists, use --force)"))
            continue
        if exists:
            shutil.rmtree(out)
        dest.mkdir(parents=True, exist_ok=True)
        shutil.copytree(s.path.parent, out, ignore=IGNORE)
        rows.append((s.name, out, "replaced" if exists else "installed"))
    return rows


def pack(plugin: Plugin, out_dir: Path) -> Path:
    """Zip the plugin folder (manifest at the top level of the archive) for sharing without a marketplace."""
    out_dir.mkdir(parents=True, exist_ok=True)
    zpath = out_dir / f"{plugin.name}-{plugin.version}.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(plugin.root.rglob("*")):
            if f.is_file() and "__pycache__" not in f.parts and f.suffix != ".pyc":
                z.write(f, f.relative_to(plugin.root).as_posix())
    return zpath
