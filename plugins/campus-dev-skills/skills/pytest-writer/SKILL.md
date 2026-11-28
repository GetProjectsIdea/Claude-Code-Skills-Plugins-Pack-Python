---
name: pytest-writer
description: Write focused pytest unit tests for a Python module, covering normal cases, edge cases and errors, then run them and fix failing tests (not the code under test) until they pass.
when_to_use: Use when the user asks to add tests, write unit tests, improve test coverage, or create pytest cases for a Python file or function.
argument-hint: "[path/to/module.py]"
allowed-tools: Read Glob Grep Edit Write Bash(python3 -m pytest *) Bash(pytest *)
license: MIT
---

# Pytest writer

Read [reference.md](reference.md) for the house style before writing tests.

## Steps

1. Read the module in `$ARGUMENTS` (or ask which module if none is given) and list its public functions.
2. For each function, plan at least: one normal case, one edge case (empty input, zero, boundary) and one error case.
3. Write the tests in `tests/test_<module>.py`. Use `pytest.mark.parametrize` for tables of inputs and `tmp_path` for files.
4. Run `python3 -m pytest -q`. If a test fails because the test is wrong, fix the test. If the code is wrong,
   stop and explain the bug to the user instead of changing the code silently.
5. Report how many tests you added and what each group covers.

## Rules

- No network calls and no real API keys in tests. Mock them.
- Keep each test under 15 lines and give it a name that reads like a sentence.
