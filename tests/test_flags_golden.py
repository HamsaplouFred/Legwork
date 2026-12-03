"""The 23 rules v3 did not change must give the same result on the real DB as before v3."""

import json
import sqlite3
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "receipts.db"
GOLDEN = json.loads((ROOT / "tests/fixtures/flags_golden.json").read_text())


# shortcut: reads the local receipts.db as of 2026-12-03;
# recapture the fixture after collectors refresh evidence.
@pytest.mark.skipif(not DB.exists(), reason="no local receipts.db")
def test_unchanged_rules_match_golden():
    con = sqlite3.connect(DB)
    rows = con.execute(
        "SELECT p.slug, f.rule_id, f.triggered FROM flags f JOIN projects p ON p.id = f.project_id"
    ).fetchall()
    now = {(s, r): t for s, r, t in rows}
    diffs = [g for g in GOLDEN if now.get((g["slug"], g["rule_id"]), "missing") != g["triggered"]]
    assert len(GOLDEN) == 920 and not diffs, diffs[:5]
