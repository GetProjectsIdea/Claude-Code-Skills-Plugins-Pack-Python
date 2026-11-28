# Test style guide

- File names: `tests/test_<module>.py`; function names: `test_<behaviour>_<condition>`.
- Arrange, act, assert: one blank line between each part.
- Prefer `pytest.raises(ValueError, match="...")` over bare `pytest.raises`.
- Use fixtures for shared setup; keep them in `tests/conftest.py`.
- Use `tmp_path` instead of writing into the repository.
- Mark slow tests with `@pytest.mark.slow` so `pytest -m "not slow"` stays fast.
