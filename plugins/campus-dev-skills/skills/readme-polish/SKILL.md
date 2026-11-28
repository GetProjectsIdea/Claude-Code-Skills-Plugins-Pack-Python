---
name: readme-polish
description: Review and improve a project's README.md so recruiters and examiners can understand, install and run the project, using a scored checklist of required sections.
when_to_use: Use when the user asks to improve, fix, review or write a README, GitHub profile project page, or project documentation front page.
allowed-tools: Read Edit Bash(python3 ${CLAUDE_SKILL_DIR}/scripts/readme_check.py *)
license: MIT
---

# README polish

1. Score the current README:

   ```bash
   python3 ${CLAUDE_SKILL_DIR}/scripts/readme_check.py README.md
   ```

   The script prints a score out of 100 and the missing sections.
2. Show the user the score and the missing sections first.
3. Propose the missing sections using facts from the code (real commands, real file names).
   Ask before overwriting the file, then edit it.
4. Run the checker again and report the new score.

Keep badges to a minimum, put the run command in the first screen, and add a screenshot placeholder
if the project has a UI.
