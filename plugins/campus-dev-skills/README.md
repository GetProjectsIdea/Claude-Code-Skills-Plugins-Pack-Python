# Campus Dev Skills (Claude Code plugin)

Five Claude Code skills and one subagent for computer science students working on final-year and mini projects.

| Skill | Run it as | What it does |
|---|---|---|
| viva-prep | `/campus-dev-skills:viva-prep [folder]` or ask about your viva | Generates likely examiner questions from your README and code, then writes short model answers |
| project-report | `/campus-dev-skills:project-report [chapter]` | Drafts a report outline or one chapter (abstract, design, testing...) from the real code |
| pytest-writer | `/campus-dev-skills:pytest-writer path/to/module.py` | Writes and runs pytest tests for normal, edge and error cases |
| commit-message | `/campus-dev-skills:commit-message` (manual only) | Writes a Conventional Commits message for staged changes |
| readme-polish | `/campus-dev-skills:readme-polish` | Scores your README out of 100 and fills the missing sections |

Subagent: `@agent-campus-dev-skills:code-mentor` explains concepts step by step with tiny examples.

## Install

```text
/plugin marketplace add GetProjectsIdea/Claude-Code-Skills-Plugins-Pack-Python
/plugin install campus-dev-skills@getprojects-skills
```

Or try it for one session without installing: `claude --plugin-dir ./plugins/campus-dev-skills`.

The bundled helper scripts (`viva_questions.py`, `readme_check.py`) use only the Python standard library.
Full tutorial: https://getprojects.org/claude-code-skills-plugins-pack-python/ · MIT License.
