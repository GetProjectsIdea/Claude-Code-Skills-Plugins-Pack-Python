---
name: project-report
description: Draft a final-year project report outline and chapter drafts (abstract, introduction, literature survey, system design, implementation, testing, conclusion) from the code in the current repository.
when_to_use: Use when the user asks for a project report, synopsis, black book, documentation chapter, abstract, or literature survey for a college project.
argument-hint: "[chapter]"
allowed-tools: Read Glob Grep
license: MIT
---

# Project report writer

Follow the chapter template in [templates/report-outline.md](templates/report-outline.md).

## Steps

1. Read `README.md`, the dependency files (`requirements.txt`, `pyproject.toml`, `package.json`) and the main source files.
2. If `$ARGUMENTS` names one chapter (for example `abstract` or `testing`), write only that chapter. Otherwise write the full outline with 3–5 bullet points per section.
3. Fill every section with facts from the code: real module names, real libraries and their versions, the real test command.
4. Add a *Figures to include* list (architecture diagram, ER diagram, use-case diagram, screenshots) with a one-line caption idea for each.
5. End with a references list. Only cite sources the user gave you or official documentation URLs; mark anything else `[add citation]`.

## Rules

- Write in formal academic English, third person, past tense for work done.
- Do not pad with filler. University guides prefer clear 150–250 word abstracts.
- Never fabricate survey papers, authors or results.
