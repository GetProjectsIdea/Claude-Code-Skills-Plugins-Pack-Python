#!/usr/bin/env python3
"""Generate a viva question bank from a project folder.

Standard library only, so it runs anywhere Claude Code runs Python.
Usage: python3 viva_questions.py [project_dir] [--format markdown|json] [--max N]
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from pathlib import Path

SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", "dist", "build", ".pytest_cache"}

# import name -> (display name, question about it)
STACK = {
    "flask": ("Flask", "Why did you choose Flask over Django for this project, and how does routing work in your app?"),
    "django": ("Django", "Explain the Model-View-Template flow in your Django app."),
    "fastapi": ("FastAPI", "How does FastAPI validate request data in your endpoints?"),
    "sqlite3": ("SQLite", "Why SQLite? What changes if 500 students use the app at the same time?"),
    "sqlalchemy": ("SQLAlchemy", "What is an ORM and how does SQLAlchemy map your tables to classes?"),
    "pymysql": ("MySQL", "How do you prevent SQL injection in your MySQL queries?"),
    "pandas": ("pandas", "Which pandas operations does your project rely on, and why not plain Python lists?"),
    "numpy": ("NumPy", "Why is NumPy faster than Python loops for your calculations?"),
    "sklearn": ("scikit-learn", "Which model did you train, how did you split the data, and what accuracy did you get?"),
    "tensorflow": ("TensorFlow", "Describe your neural network layers and why you chose them."),
    "torch": ("PyTorch", "Walk through one training step of your PyTorch model."),
    "cv2": ("OpenCV", "Which OpenCV functions process the image, and in what order?"),
    "requests": ("requests", "Which external API do you call and how do you handle it being down?"),
    "csv": ("CSV export", "How is the CSV file generated and how do you handle commas inside values?"),
    "streamlit": ("Streamlit", "How does Streamlit re-run your script when a widget changes?"),
    "pytest": ("pytest", "Show one test you wrote and explain what it proves."),
    "ollama": ("Ollama", "Why run the language model locally with Ollama instead of a cloud API?"),
}

BASICS = [
    "Explain your project in two minutes: the problem, the users and the solution.",
    "What are the main modules of the project and what does each one do?",
    "What was the hardest bug you faced and how did you fix it?",
]
DESIGN = [
    "Draw the architecture of your system. Where does data enter and where is it stored?",
    "Why did you structure the code into these files instead of one big file?",
]
TESTING_NONE = "You have no automated tests. How did you check that the project works, and what would you test first?"
FUTURE = [
    "What are the current limitations of your project?",
    "How would you deploy this project for real users?",
]


def iter_files(root: Path, suffixes: tuple[str, ...]) -> list[Path]:
    out = []
    for p in sorted(root.rglob("*")):
        if p.is_file() and p.suffix in suffixes and not (set(p.relative_to(root).parts) & SKIP_DIRS):
            out.append(p)
    return out


def python_imports(path: Path) -> set[str]:
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="ignore"))
    except SyntaxError:
        return set()
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            names.add(node.module.split(".")[0])
    return names


def python_functions(path: Path) -> list[str]:
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="ignore"))
    except SyntaxError:
        return []
    return [n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and not n.name.startswith("_")]


def readme_title(root: Path) -> str:
    readme = root / "README.md"
    if readme.exists():
        for line in readme.read_text(encoding="utf-8", errors="ignore").splitlines():
            m = re.match(r"#\s+(.+)", line)
            if m:
                return m.group(1).strip()
    return root.resolve().name


def build_bank(root: Path, max_per_group: int = 6) -> dict:
    root = Path(root)
    py_files = iter_files(root, (".py",))
    imports: set[str] = set()
    funcs: list[tuple[str, str]] = []
    for f in py_files:
        imports |= python_imports(f)
        rel = f.relative_to(root).as_posix()
        if not rel.startswith("tests/") and not f.name.startswith("test_"):
            funcs += [(rel, fn) for fn in python_functions(f)]
    stack = [STACK[i][0] for i in sorted(STACK) if i in imports]
    has_tests = any(f.name.startswith("test_") or "tests" in f.parts for f in py_files)

    design = list(DESIGN) + [f"Walk through `{fn}()` in `{rel}`. What input does it take and what does it return?" for rel, fn in funcs[:4]]
    tech = [STACK[i][1] for i in sorted(STACK) if i in imports and i != "pytest"]
    testing = ([STACK["pytest"][1], "Which edge cases do your tests cover, and which are still missing?"]
               if has_tests else [TESTING_NONE])
    groups = {
        "Basics": BASICS,
        "Design": design,
        "Tech stack": tech or ["Which language and libraries did you use, and why?"],
        "Testing": testing,
        "Future scope": FUTURE,
    }
    groups = {k: v[:max_per_group] for k, v in groups.items()}
    return {"project": readme_title(root), "stack": stack, "python_files": len(py_files),
            "has_tests": has_tests, "groups": groups,
            "total": sum(len(v) for v in groups.values())}


def to_markdown(bank: dict) -> str:
    lines = [f"# Viva question bank: {bank['project']}", "",
             f"Detected stack: {', '.join(bank['stack']) or 'not detected'}", ""]
    n = 1
    for group, qs in bank["groups"].items():
        lines += [f"## {group}", ""]
        for q in qs:
            lines.append(f"{n}. {q}")
            n += 1
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("project", nargs="?", default=".")
    ap.add_argument("--format", choices=["markdown", "json"], default="markdown")
    ap.add_argument("--max", type=int, default=6, help="max questions per group")
    a = ap.parse_args(argv)
    root = Path(a.project)
    if not root.is_dir():
        print(f"error: {root} is not a folder", file=sys.stderr)
        return 2
    bank = build_bank(root, a.max)
    print(json.dumps(bank, indent=2) if a.format == "json" else to_markdown(bank), end="" if a.format == "markdown" else "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
