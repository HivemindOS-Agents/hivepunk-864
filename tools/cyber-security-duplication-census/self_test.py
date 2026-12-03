#!/usr/bin/env python3
"""Offline self-test for duplication_census.py. Synthetic temp data only."""
import csv
import io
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
    check("cluster indices 0;1;2", c["clusters"][0]["indices"] == [0, 1, 2])
    check("defaults min_size 2 top 10", c["min_size"] == 2 and c["top"] == 10 and c["clusters_total"] == 1)
    check("empty_rows 0 on clean data", c["empty_rows"] == 0 and c["include_empty"] is False)
    # Each normalized text has length 18: 'ask about phishing', 'how to patch a cve', 'unique question 42'.
    check("mean_norm_len 18", c["mean_norm_len"] == 18.0)
    check("median_norm_len 18", c["median_norm_len"] == 18.0)
    check("max_norm_len 18", c["max_norm_len"] == 18)

    c2 = dc.census(rows, flag_threshold=0.9)
    check("not flagged under high threshold", c2["flagged"] is False)
    report = dc.format_report(c)
    check("FLAG line names dataset", "FLAG: Vyber07/cyber-security" in report)
    check("report prints empty_rows", "empty_rows: 0" in report)
    check("report prints mean_norm_len", "mean_norm_len: 18.0000" in report)
    check("OK line under high threshold", dc.format_report(c2).startswith("dataset:") and "\nOK: Vyber07/cyber-security" in dc.format_report(c2))

    c_min4 = dc.census(rows, min_size=4)
    check("min_size 4 filters 3-row cluster", c_min4["near_duplicate_clusters"] == 0 and c_min4["near_duplicate_rows"] == 0 and c_min4["clusters"] == [] and c_min4["clusters_total"] == 0)
    c_min3 = dc.census(rows, min_size=3)
    check("min_size 3 keeps 3-row cluster", c_min3["near_duplicate_clusters"] == 1 and c_min3["clusters"][0]["size"] == 3)
    c_min1 = dc.census(rows, min_size=1)
    check("min_size 1 clamps to 2", c_min1["min_size"] == 2 and c_min1["near_duplicate_clusters"] == 1)
    c_top0 = dc.census(rows, top=0)
    check("top 0 shows no clusters but counts them", c_top0["clusters"] == [] and c_top0["clusters_total"] == 1 and c_top0["near_duplicate_clusters"] == 1)
    c_top1 = dc.census(rows, top=1)
    check("top 1 shows one cluster", len(c_top1["clusters"]) == 1)

    rows_e = [{"text": ""}, {"text": "!!!"}, {"text": "hello"}, {"text": "hello"}]
    c_e = dc.census(rows_e)
    check("empty_rows counted", c_e["empty_rows"] == 2)
    check("default skips empty clusters", c_e["near_duplicate_clusters"] == 1 and c_e["unique_normalized"] == 1 and c_e["duplicate_rows"] == 1)
    check("default exact groups skip empty string", c_e["exact_duplicate_groups"] == 1)
    check("empty census mean len from considered only", c_e["mean_norm_len"] == 5.0 and c_e["max_norm_len"] == 5)
    c_e_inc = dc.census(rows_e, include_empty=True)
    check("include_empty clusters empty hash", c_e_inc["near_duplicate_clusters"] == 2 and c_e_inc["unique_normalized"] == 2 and c_e_inc["include_empty"] is True)
    check("include_empty duplicate_rows 2", c_e_inc["duplicate_rows"] == 2)
    check("include_empty mean len includes zero lengths", c_e_inc["mean_norm_len"] == 2.5 and c_e_inc["median_norm_len"] == 2.5)

    empty = dc.census([], flag_threshold=0.05)
    check("empty census safe", empty["total_rows"] == 0 and empty["duplication_rate"] == 0.0 and empty["flagged"] is False and empty["empty_rows"] == 0)
    check("empty census length stats zero", empty["mean_norm_len"] == 0.0 and empty["median_norm_len"] == 0.0 and empty["max_norm_len"] == 0)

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

        json_path = os.path.join(d, "data.json")
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump({"meta": "x", "data": rows}, f)
        check("JSON data-key load count", len(dc.load_rows(json_path)) == 5)
        check("JSON data-key census matches", dc.census(dc.load_rows(json_path))["unique_normalized"] == 3)

        empty_csv = os.path.join(d, "empty.csv")
        with open(empty_csv, "w", encoding="utf-8") as f:
            f.write("text,label\n,...\n!!!,x\na,1\na,1\n")
        check("CSV empty fixture loads 4 rows", len(dc.load_rows(empty_csv)) == 4)
        check("CSV empty census default", dc.census(dc.load_rows(empty_csv))["empty_rows"] == 2 and dc.census(dc.load_rows(empty_csv))["near_duplicate_clusters"] == 1)
        check("CSV empty census include_empty", dc.census(dc.load_rows(empty_csv), include_empty=True)["near_duplicate_clusters"] == 2)

        out_json = os.path.join(d, "sub", "census.json")
        written = dc.write_out(c, out_json)
        check("write_out JSON path returned", written == out_json and os.path.isfile(out_json))
        with open(out_json, encoding="utf-8") as f:
            parsed_out = json.load(f)
        check("write_out JSON round-trips census", parsed_out["total_rows"] == 5 and parsed_out["clusters"][0]["indices"] == [0, 1, 2])
        check("write_out JSON has length stats", parsed_out["mean_norm_len"] == 18.0 and parsed_out["max_norm_len"] == 18)

        out_csv = os.path.join(d, "clusters.csv")
        dc.write_out(c, out_csv)
        with open(out_csv, encoding="utf-8") as f:
            cluster_rows = list(csv.DictReader(io.StringIO(f.read())))
        check("write_out CSV one cluster row", len(cluster_rows) == 1)
        check("write_out CSV indices field", cluster_rows[0]["indices"] == "0;1;2" and cluster_rows[0]["size"] == "3")
        check("write_out CSV preview", cluster_rows[0]["preview"] == "ask about phishing")

        proc = subprocess.run([sys.executable, SCRIPT, csv_path], capture_output=True, text=True)
        check("CLI flagged exits 1", proc.returncode == 1)
        check("CLI prints FLAG line", "FLAG: Vyber07/cyber-security" in proc.stdout)
        check("CLI prints mean_norm_len", "mean_norm_len: 18.0000" in proc.stdout)
        proc2 = subprocess.run([sys.executable, SCRIPT, csv_path, "--flag-threshold", "0.9"], capture_output=True, text=True)
        check("CLI unflagged exits 0", proc2.returncode == 0)
        check("CLI JSON parses", json.loads(subprocess.run([sys.executable, SCRIPT, csv_path, "--json"], capture_output=True, text=True).stdout)["total_rows"] == 5)
        check("CLI JSON has length stats", json.loads(subprocess.run([sys.executable, SCRIPT, csv_path, "--json"], capture_output=True, text=True).stdout)["median_norm_len"] == 18.0)
        proc_min = subprocess.run([sys.executable, SCRIPT, csv_path, "--min-size", "4", "--json"], capture_output=True, text=True)
        check("CLI --min-size 4 filters cluster", json.loads(proc_min.stdout)["near_duplicate_clusters"] == 0)
        proc_top = subprocess.run([sys.executable, SCRIPT, csv_path, "--top", "0", "--json"], capture_output=True, text=True)
        check("CLI --top 0 shows no clusters", json.loads(proc_top.stdout)["clusters"] == [] and json.loads(proc_top.stdout)["clusters_total"] == 1)
        proc_e = subprocess.run([sys.executable, SCRIPT, empty_csv, "--json"], capture_output=True, text=True)
        check("CLI default skips empty", json.loads(proc_e.stdout)["empty_rows"] == 2 and json.loads(proc_e.stdout)["near_duplicate_clusters"] == 1)
        proc_ei = subprocess.run([sys.executable, SCRIPT, empty_csv, "--include-empty", "--json"], capture_output=True, text=True)
        check("CLI --include-empty counts empty", json.loads(proc_ei.stdout)["near_duplicate_clusters"] == 2)
        cli_out = os.path.join(d, "cli.json")
        proc_out = subprocess.run([sys.executable, SCRIPT, csv_path, "--out", cli_out], capture_output=True, text=True)
        check("CLI --out exits 1 flagged", proc_out.returncode == 1)
        with open(cli_out, encoding="utf-8") as f:
            check("CLI --out JSON parses", json.load(f)["near_duplicate_clusters"] == 1)
        proc3 = subprocess.run([sys.executable, SCRIPT, os.path.join(d, "missing.csv")], capture_output=True, text=True)
        check("CLI missing file exits 2", proc3.returncode == 2 and proc3.stderr.startswith("BAD:"))

    print("--- %d failure(s) ---" % len(failures))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
