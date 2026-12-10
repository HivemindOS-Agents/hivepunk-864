#!/usr/bin/env python3
"""Offline self-test for verify.py. Synthetic temp fixtures only; no network."""
import csv
import hashlib
import io
import json
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import verify as v  # noqa: E402

FAIL = []


def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        FAIL.append(name)


def make(root, rows=15, columns=None, readme="# checklist\n"):
    (root / "data").mkdir(parents=True)
    if readme is not None:
        (root / "README.md").write_text(readme, encoding="utf-8")
    cols = columns or v.COLUMNS
    with open(root / v.CSV_REL, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for i in range(rows):
            w.writerow({c: ("5799" if c == "issue_number" else
                            "r%d" % i if c == "repro_id" else
                            "cat" if c == "category" else
                            "item %d" % i if c == "checklist_item" else
                            "pending") for c in cols})


def run(args):
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = v.main(args)
    return code, buf.getvalue()


def fake_result(files, rows=15, failures=None):
    return {"style": "x", "failures": failures or [], "columns": list(v.COLUMNS),
            "rows": rows, "files": files}


def main():
    check("columns constant", v.COLUMNS == ["issue_number", "repro_id", "category", "checklist_item", "status"])
    check("rows constant", v.EXPECTED_ROWS == 15)
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        src = t / "src"
        make(src)
        before_csv = v.sha256_file(src / v.CSV_REL)
        before_readme = (src / "README.md").read_bytes()
        rec = v.verify_folder(src)
        check("valid folder ok", rec["verification_ok"] is True and rec["verification_failures"] == [])
        check("styles agree on valid", rec["styles_agree"] is True and len(rec["styles"]) == 3)
        check("three styles named", [s["style"] for s in rec["styles"]] == ["build", "status", "gate"])
        check("rows 15 recorded", rec["rows"] == 15)
        check("sha256/bytes recorded", bool(rec["files"]) and all(
            f["sha256"] == hashlib.sha256((src / f["path"]).read_bytes()).hexdigest()
            and f["bytes"] == (src / f["path"]).stat().st_size for f in rec["files"]))
        check("default NOT PUBLISHED", rec["publish_status"] == v.NOT_PUBLISHED
              and rec["fetched_live_url"] is None and rec["observed_http_status"] is None)
        out = t / "out" / "rec.json"
        code, txt = run([str(src), "--out", str(out)])
        saved = json.loads(out.read_text(encoding="utf-8"))
        check("cli valid exit0", code == 0)
        check("cli record not published", saved["publish_status"] == v.NOT_PUBLISHED and saved["fetched_live_url"] is None)
        check("cli prints agreement", "styles_agree=True" in txt and "rows=15" in txt)
        # Observed HTTP: 404 stays NOT PUBLISHED, 200 records live URL.
        for status, want_published in ((404, False), (500, False), (None, False), (200, True), (201, True)):
            r = v.verify_folder(src, observed_http=status)
            if want_published:
                check("observed %s published" % status, r["fetched_live_url"] == r["expected_url"]
                      and r["publish_status"].startswith("PUBLISHED"))
            else:
                check("observed %s NOT PUBLISHED" % status, r["fetched_live_url"] is None
                      and r["publish_status"] == v.NOT_PUBLISHED and r["observed_http_status"] == status)
        code, txt = run([str(src), "--observed-http", "404"])
        check("cli 404 not published, no live_url", code == 0 and "NOT PUBLISHED" in txt and "live_url=" not in txt)
        code, txt = run([str(src), "--observed-http", "200"])
        check("cli 200 records live_url", code == 0 and "live_url=https://" in txt)
        # Rejections.
        for label, kw, needle in (("14-row", {"rows": 14}, "row count 14"),
                                  ("wrong-column", {"columns": ["a", "b"]}, "columns mismatch"),
                                  ("missing-README", {"readme": None}, "README.md missing or empty"),
                                  ("empty-README", {"readme": ""}, "README.md missing or empty")):
            d = t / ("bad-" + label)
            make(d, **kw)
            r = v.verify_folder(d)
            check("rejects " + label, r["verification_ok"] is False
                  and any(needle in f for f in r["verification_failures"]))
            code, txt = run([str(d), "--out", str(t / (label + ".json"))])
            check("cli rejects " + label, code == 1 and not (t / (label + ".json")).exists())
        # Output inside source refused.
        inside = src / "rec.json"
        code, txt = run([str(src), "--out", str(inside)])
        check("inside-source out refused exit2", code == 2 and not inside.exists())
        nested = src / "data" / "rec.json"
        code, txt = run([str(src), "--out", str(nested)])
        check("nested inside-source out refused", code == 2 and not nested.exists())
        # Comparator: mismatch detection (unit-level, synthetic results).
        good = fake_result([{"path": "README.md", "bytes": 3, "sha256": "a"}])
        diff_sha = fake_result([{"path": "README.md", "bytes": 3, "sha256": "b"}])
        diff_rows = fake_result([{"path": "README.md", "bytes": 3, "sha256": "a"}], rows=14)
        check("compare identical agree", v.compare_styles([good, fake_result(good["files"])]) is True)
        check("compare sha mismatch disagrees", v.compare_styles([good, diff_sha]) is False)
        check("compare rows mismatch disagrees", v.compare_styles([good, diff_rows]) is False)
        check("missing folder exit2", run([str(t / "nope")])[0] == 2)
        check("bad name exit2", run([str(src), "--name", "bad name"])[0] == 2)
        check("source csv unchanged", v.sha256_file(src / v.CSV_REL) == before_csv)
        check("source readme unchanged", (src / "README.md").read_bytes() == before_readme)
        check("no upload action", rec["upload_action"].startswith("none"))
    print("NOTE synthetic temp data only; no network; no upload; no publish or live URL claimed")
    print("NOTE real dataset folder and real observed HTTP status are untested here")
    print("--- %d failure(s) ---" % len(FAIL))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
