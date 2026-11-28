# Claude Code Skills and Plugins Pack in Python

An installable **Claude Code skills** pack for computer science students, packaged as a Claude Code plugin with its own marketplace, plus **skillpack**, a small Python tool that validates skills, estimates their context cost and runs offline trigger evals before you publish.

Built for BTech, MCA and MTech final-year and mini projects. Full step-by-step tutorial: **[Claude Code Skills and Plugins Pack in Python on GetProjects](https://getprojects.org/claude-code-skills-plugins-pack-python/)**.

![skillpack validate output](docs/screenshots/validate.png)

![skillpack trigger evals](docs/screenshots/trigger-evals.png)

## Features

- **5 ready-to-use skills** in the `campus-dev-skills` plugin:
  `viva-prep`, `project-report`, `pytest-writer`, `commit-message` (manual only) and `readme-polish`.
- **1 subagent**, `code-mentor`, that explains concepts step by step.
- **Bundled helper scripts** (standard library only): a viva question generator and a README scorer.
- **Marketplace catalogue** (`.claude-plugin/marketplace.json`) so anyone can install with two commands.
- **skillpack CLI** in Python:
  - `validate`: checks the marketplace, `plugin.json`, every `SKILL.md` frontmatter field, missing files, unreachable skills and agents.
  - `budget`: estimates the tokens each skill costs on every turn versus only when used.
  - `eval`: runs trigger evals from YAML (does the right prompt load the right skill, and do unrelated prompts load nothing?). Keyword (BM25) backend for CI, optional local Ollama backend.
  - `install`, `pack`, `new-skill`, `list`.
- **80 pytest tests** and a GitHub Actions workflow.

## Tech stack

| Part | Choice |
|---|---|
| Skills | Markdown `SKILL.md` with YAML frontmatter (Agent Skills format used by Claude Code) |
| Plugin | `.claude-plugin/plugin.json` manifest, `skills/`, `agents/` |
| Tooling | Python 3.10+, PyYAML, argparse |
| Tests | pytest |
| Optional | Ollama for the model-based trigger router |

## Project structure

```text
Claude-Code-Skills-Plugins-Pack-Python/
├── .claude-plugin/marketplace.json        # marketplace "getprojects-skills"
├── plugins/campus-dev-skills/
│   ├── .claude-plugin/plugin.json         # plugin manifest (+ icon.png)
│   ├── skills/
│   │   ├── viva-prep/        SKILL.md, scripts/viva_questions.py
│   │   ├── project-report/   SKILL.md, templates/report-outline.md
│   │   ├── pytest-writer/    SKILL.md, reference.md
│   │   ├── commit-message/   SKILL.md
│   │   └── readme-polish/    SKILL.md, scripts/readme_check.py
│   ├── agents/code-mentor.md
│   └── evals/viva-from-readme/            # sample case for `claude plugin eval`
├── skillpack/                             # the Python validator / budget / eval harness
├── evals/triggers.yaml                    # 24 trigger-eval cases
├── examples/attendance-tracker/           # sample student project for the demos
└── tests/                                 # pytest suite
```

## Installation

### Install the skills in Claude Code

From inside a Claude Code session:

```text
/plugin marketplace add GetProjectsIdea/Claude-Code-Skills-Plugins-Pack-Python
/plugin install campus-dev-skills@getprojects-skills
```

Or load it for one session without installing:

```bash
git clone https://github.com/GetProjectsIdea/Claude-Code-Skills-Plugins-Pack-Python.git
cd Claude-Code-Skills-Plugins-Pack-Python
claude --plugin-dir ./plugins/campus-dev-skills
```

Prefer standalone skills (no plugin prefix)? Copy them into your project:

```bash
skillpack install --scope project          # -> ./.claude/skills/
skillpack install --scope user --skill viva-prep   # -> ~/.claude/skills/
```

### Install the skillpack tool

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

## Usage

```bash
skillpack validate .                 # marketplace + plugin + every SKILL.md
skillpack list                       # how each skill can be invoked
skillpack budget --max-always 600    # always-on vs on-use token estimate
skillpack eval evals/triggers.yaml   # trigger evals, exits 1 below the threshold
skillpack eval --backend ollama --model qwen3:4b   # optional, needs `ollama serve`
skillpack new-skill lab-record --description "Write a lab record entry with aim, procedure, code and output"
skillpack pack                       # dist/campus-dev-skills-1.0.0.zip
```

Try the bundled scripts on the sample project:

```bash
python3 plugins/campus-dev-skills/skills/viva-prep/scripts/viva_questions.py examples/attendance-tracker
python3 plugins/campus-dev-skills/skills/readme-polish/scripts/readme_check.py examples/attendance-tracker/README.md
```

In Claude Code, just ask naturally ("my viva is next week, what will they ask?") or run a skill directly, for example `/campus-dev-skills:viva-prep examples/attendance-tracker`.

If you have the Claude Code CLI, also run the official checks:

```bash
claude plugin validate .
claude plugin validate ./plugins/campus-dev-skills --profile directory
```

## Running tests

```bash
pytest -q
```

## Safe use

The skills only read your project and suggest text; `commit-message` prints a message and never commits, and `readme-polish` asks before editing. Review any third-party plugin before installing it, because skills and hooks run with your permissions.

## License

MIT License. See [LICENSE](LICENSE). Made by [GetProjects](https://getprojects.org/) for students.
