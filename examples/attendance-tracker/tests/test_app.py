import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
flask = pytest.importorskip("flask")
import app  # noqa: E402


def test_monthly_percentage(tmp_path):
    con = app.get_db(tmp_path / "a.db")
    app.mark_attendance(con, "21CS01", "2026-11-02", True)
    app.mark_attendance(con, "21CS01", "2026-11-03", False)
    assert app.monthly_percentage(con, "21CS01", "2026-11") == 50.0
