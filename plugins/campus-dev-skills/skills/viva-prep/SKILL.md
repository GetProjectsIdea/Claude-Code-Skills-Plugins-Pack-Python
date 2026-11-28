---
name: viva-prep
description: Prepare a student for a final-year project viva or demo by generating likely examiner questions with short model answers from the project's README and source code.
when_to_use: Use when the user mentions a viva, viva voce, project defence, external examiner, demo day, or asks what questions a teacher might ask about their project.
argument-hint: "[project-folder]"
allowed-tools: Read Glob Grep Bash(python3 ${CLAUDE_SKILL_DIR}/scripts/viva_questions.py *)
license: MIT
---

# Viva preparation

You help a BTech, MCA or MTech student get ready for a project viva.

## Steps

1. Run the bundled question generator on the project folder (default: the current directory):

   ```bash
   python3 ${CLAUDE_SKILL_DIR}/scripts/viva_questions.py $ARGUMENTS --format markdown
   ```

   It reads `README.md` and the source files, detects the tech stack, and prints a question bank grouped into
   *Basics*, *Design*, *Tech stack*, *Testing* and *Future scope*.
2. Read the files the questions mention so your answers are about **this** project, not a generic one.
3. For each question write a model answer of 2–4 sentences in simple English. Point to the file and function
   that proves the answer, for example `app.py: mark_attendance()`.
4. Finish with the five questions the student is most likely to get wrong and a one-line tip for each.

## Rules

- Never invent features. If the code does not show something, say "not implemented yet" and suggest it as future scope.
- Keep answers short enough to say aloud in 30 seconds.
- If the user writes in Hinglish, you may answer in Hinglish, but keep technical terms in English.
