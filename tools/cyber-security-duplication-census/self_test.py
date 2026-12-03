#!/usr/bin/env python3
"""Offline self-test for duplication_census.py. Synthetic temp data only."""
import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import duplication_census as dc  # noqa: E402

ROOT = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(ROOT, "duplication_census.py")


def main():
    failures = []

    def check(name, ok):
        print(("PASS " if ok else "FAIL ") + name)
        if not ok:
            failures.append(name)

    check("normalize lowercases and strips punct", dc.normalize("Hello,  WORLD! https://x.y/z") == "hello world")
    check("near dup hash equal", dc.norm_hash("Hello, world!") == dc.norm_hash("hello world"))
    check("different text hash differs", dc.norm_hash("hello world") != dc.norm_hash("hello there"))

    rows = [
        {"text": "Ask about phishing", "label": "a"},
        {"text": "Ask about phishing", "label": "a"},
        {"text": "ask about phishing!", "label": "a"},
        {"text": "How to patch a CVE?", "label": "b"},
        {"text": "Unique question 42", "label": "c"},
    ]
    c = dc.census(rows, flag_threshold=0.05)
    check("total_rows 5", c["total_rows"] == 5)
    check("text column picked", c["text_column"] == "text")
    check("unique_normalized 3", c["unique_normalized"] == 3)
    check("exact groups 1", c["exact_duplicate_groups"] == 1)
    check("exact rows 2", c["exact_duplicate_rows"] == 2)
    check("near clusters 1", c["near_duplicate_clusters"] == 1)
    check("near rows 3", c["near_duplicate_rows"] == 3)
    check("duplicate_rows 2", c["duplicate_rows"] == 2)
    check("flagged over threshold", c["flagged"] is True)
    check("cluster preview normalized", c["clusters"][0]["preview"] == "ask about phishing")

    c2 = dc.census(rows, flag_threshold=0.9)
    check("not flagged under high threshold", c2["flagged"] is False)
    report = dc.format_report(c)
    check("FLAG line names dataset", "FLAG: Vyber07/cyber-security" in report)
    check("OK line under high threshold", dc.format_report(c2).startswith("dataset:") and "\nOK: Vyber07/cyber-security" in dc.format_report(c2))

    empty = dc.census([], flag_threshold=0.05)
    check("empty census safe", empty["total_rows"] == 0 and empty["duplication_rate"] == 0.0 and empty["flagged"] is False)

    with tempfile.TemporaryDirectory() as d:
        csv_path = os.path.join(d, "data.csv")
        with open(csv_path, "w", encoding="utf-8") as f:
            f.write("text,label\n")
            for r in rows:
                f.write("%s,%s\n" % (r["text"], r["label"]))
        loaded = dc.load_rows(csv_path)
        check("CSV load count", len(loaded) == 5)
        check("CSV census matches", dc.census(loaded)["unique_normalized"] == 3)

        jsonl_path = os.path.join(d, "data.jsonl")
        with open(jsonl_path, "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")
        check("JSONL load count", len(dc.load_rows(jsonl_path)) == 5)

        proc = subprocess.run([sys.executable, SCRIPT, csv_path], capture_output=True, text=True)
        check("CLI flagged exits 1", proc.returncode == 1)
        check("CLI prints FLAG line", "FLAG: Vyber07/cyber-security" in proc.stdout)
        proc2 = subprocess.run([sys.executable, SCRIPT, csv_path, "--flag-threshold", "0.9"], capture_output=True, text=True)
        check("CLI unflagged exits 0", proc2.returncode == 0)
        check("CLI JSON parses", json.loads(subprocess.run([sys.executable, SCRIPT, csv_path, "--json"], capture_output=True, text=True).stdout)["total_rows"] == 5)
        proc3 = subprocess.run([sys.executable, SCRIPT, os.path.join(d, "missing.csv")], capture_output=True, text=True)
        check("CLI missing file exits 2", proc3.returncode == 2 and proc3.stderr.startswith("BAD:"))

    print("--- %d failure(s) ---" % len(failures))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
