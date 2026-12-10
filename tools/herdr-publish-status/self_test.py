#!/usr/bin/env python3
"""Offline self-test for publish_status.py. Stdlib only, no network, no args."""
import csv
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import publish_status as ps  # noqa: E402

FAIL = []


def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        FAIL.append(name)


def make(root, rows=15, columns=None, readme="# checklist\n"):
    (root / "data").mkdir(parents=True)
    if readme is not None:
        (root / "README.md").write_text(readme, encoding="utf-8")
    cols = columns or ps.COLUMNS
    with open(root / ps.CSV_REL, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for i in range(rows):
            w.writerow({c: ("5799" if c == "issue_number" else
                            "r%d" % i if c == "repro_id" else
                            "cat" if c == "category" else
                            "item %d" % i if c == "checklist_item" else
                            "pending") for c in cols})


def main():
    check("columns constant", ps.COLUMNS == ["issue_number", "repro_id", "category",
                                            "checklist_item", "status"])
    check("rows constant", ps.EXPECTED_ROWS == 15)
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        src = t / "src"
        make(src)
        st = ps.build_status(src)
        check("verification ok", st["verification_ok"] is True and st["verification_failures"] == [])
        check("repo id", st["repo_id"] == "hivepunk-864-6951a40d/herdr-5799-dataset")
        check("starts not published", st["publish_status"] == ps.NOT_PUBLISHED
              and st["fetched_live_url"] is None and st["http_status"] is None)
        check("publish as-is flags", st["publish_as_is"] is True
              and st["do_not_regenerate"] == [ps.CSV_REL, "README.md"])
        csv_entry = [f for f in st["files"] if f["path"] == ps.CSV_REL]
        check("csv 15 rows recorded", bool(csv_entry) and csv_entry[0]["csv_data_rows"] == 15)
        check("csv sha as-is", bool(csv_entry)
              and csv_entry[0]["sha256"] == ps.sha256_file(src / ps.CSV_REL))
        out = t / "out" / "status.json"
        check("cli exit0", ps.main([str(src), "--out", str(out)]) == 0)
        saved = json.loads(out.read_text(encoding="utf-8"))
        check("cli saved not published", saved["fetched_live_url"] is None
              and saved["http_status"] is None
              and saved["publish_status"] == ps.NOT_PUBLISHED)
        f404 = ps.record_fetch(st, 404)
        check("fetch 404 stays not published", f404["fetched_live_url"] is None
              and f404["publish_status"] == ps.NOT_PUBLISHED and f404["http_status"] == 404)
        f200 = ps.record_fetch(st, 200)
        check("fetch 200 records live url", f200["fetched_live_url"] == st["expected_url"]
              and f200["http_status"] == 200 and "FETCHED 200" in f200["publish_status"])
        check("record_fetch copies, original intact", st["fetched_live_url"] is None
              and st["http_status"] is None)
        for label, kw in (("14 rows", {"rows": 14}),
                          ("bad columns", {"columns": ["a", "b"]}),
                          ("missing readme", {"readme": None}),
                          ("empty readme", {"readme": ""})):
            d = t / ("bad-" + label.replace(" ", "-"))
            make(d, **kw)
            bad = ps.build_status(d)
            check("rejects %s" % label, bad["verification_ok"] is False
                  and bool(bad["verification_failures"]))
        check("cli rejects bad folder", ps.main([
            str(t / "bad-14-rows"), "--out", str(t / "o.json")]) == 1
            and not (t / "o.json").exists())
        check("inside-source out refused", ps.main([
            str(src), "--out", str(src / "status.json")]) == 2
            and not (src / "status.json").exists())
        check("missing folder exit2", ps.main([str(t / "nope"), "--out", str(t / "x.json")]) == 2)
        check("bad name exit2", ps.main([str(src), "--name", "bad name",
                                         "--out", str(t / "y.json")]) == 2)
        after = ps.sha256_file(src / ps.CSV_REL)
        check("source csv never rewritten", after == csv_entry[0]["sha256"])
    print("NOTE synthetic temp data only; no network; no upload; no publish or live URL claimed")
    print("NOTE the real host publish and the real fetched HTTP status are untested here")
    print("--- %d failure(s) ---" % len(FAIL))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
