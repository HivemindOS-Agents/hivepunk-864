#!/usr/bin/env python3
"""Checks for diff_checklist.py — UNTESTED until the runner runs them.

Offline, stdlib-only. Run directly:
    python3 checks_diff.py
Exits 0 only when every check passes; an assertion failure exits
non-zero. Uses diff_checklist.diff_from_texts and its CLI.
Covers: template vs all-done, all-done vs template, identical
files, a bad-status row flagged and never counted as complete or
open, CLI exit 0, CLI exit 2 on a missing file. No network.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import diff_checklist  # noqa: E402

HEADER = "issue_number,repro_id,category,checklist_item,status"


def _csv(statuses):
    rows = [HEADER]
    for i, status in enumerate(statuses, 1):
        rows.append("5799,R-%02d,Environment,item %d,%s" % (i, i, status))
    return "\n".join(rows) + "\n"


def _cli(*args):
    return subprocess.run(
        [sys.executable, str(HERE / "diff_checklist.py"), *args],
        capture_output=True, text=True,
    )


def run():
    checks = 0
    template = _csv(["missing", "missing", "missing"])
    all_done = _csv(["done", "done", "done"])

    rep = diff_checklist.diff_from_texts(template, all_done)
    assert rep["changed_count"] == 3, rep
    assert rep["newly_complete"] == ["R-01", "R-02", "R-03"], rep
    assert rep["newly_open"] == [] and rep["unknown_count"] == 0, rep
    checks += 1

    rep = diff_checklist.diff_from_texts(all_done, template)
    assert rep["changed_count"] == 3, rep
    assert rep["newly_open"] == ["R-01", "R-02", "R-03"], rep
    assert rep["newly_complete"] == [] and rep["unknown_count"] == 0, rep
    checks += 1

    rep = diff_checklist.diff_from_texts(template, template)
    assert rep["changed_count"] == 0, rep
    assert rep["newly_complete"] == [] and rep["newly_open"] == [], rep
    assert rep["missing_in_other"] == [] and rep["unknown_count"] == 0, rep
    checks += 1

    bad = _csv(["missing", "in-progress", "done"])
    rep = diff_checklist.diff_from_texts(template, bad)
    assert rep["unknown_count"] == 1, rep
    assert rep["unknown"][0]["repro_id"] == "R-02", rep
    assert rep["unknown"][0]["status"] == "in-progress", rep
    assert "R-02" not in rep["newly_complete"], rep
    assert "R-02" not in rep["newly_open"], rep
    assert rep["newly_complete"] == ["R-03"], rep
    checks += 1

    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp) / "base.csv"
        other = Path(tmp) / "other.csv"
        base.write_text(template, encoding="utf-8")
        other.write_text(all_done, encoding="utf-8")
        r = _cli(str(base), str(other))
        assert r.returncode == 0, (r.returncode, r.stderr)
        assert "Changed: 3" in r.stdout, r.stdout
        checks += 1
        r = _cli(str(base), str(Path(tmp) / "missing.csv"))
        assert r.returncode == 2, (r.returncode, r.stdout, r.stderr)
        checks += 1
    return checks


if __name__ == "__main__":
    n = run()
    print("checks_diff: %d check(s) passed (UNTESTED until runner confirms)" % n)
    print("NOTE Hugging Face publish and live browser rendering untested; no live URL claimed")
