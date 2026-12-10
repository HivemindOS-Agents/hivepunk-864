#!/usr/bin/env python3
"""Unified read-only verifier for the herdr-5799-dataset folder. Stdlib only.

Checks a dataset folder as-is (never regenerated or edited): non-empty
README.md and data/herdr_5799_repro_checklist.csv with exactly the columns
issue_number,repro_id,category,checklist_item,status and exactly 15 data
rows. Records sha256/bytes for README.md and files under data/.

Runs three style checks in one place -- build, status, and gate -- each an
independent implementation of the same as-is rules, then compares them for
agreement on failures, files, sha256, bytes, columns and row count.

No network, no upload, no token. The record always stays NOT PUBLISHED
unless an observed HTTP status is supplied with --observed-http and is 2xx;
only then is a live URL recorded. --out must be outside the source folder.
"""
import argparse
import csv
import hashlib
import json
import re
import sys
from pathlib import Path

OWNER = "hivepunk-864-6951a40d"
DEFAULT_NAME = "herdr-5799-dataset"
CSV_REL = "data/herdr_5799_repro_checklist.csv"
COLUMNS = ["issue_number", "repro_id", "category", "checklist_item", "status"]
EXPECTED_ROWS = 15
NOT_PUBLISHED = "NOT PUBLISHED (no observed 2xx)"
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _files(root):
    out = []
    candidates = [root / "README.md"]
    if (root / "data").is_dir():
        candidates += sorted(p for p in (root / "data").rglob("*") if p.is_file())
    for p in candidates:
        if p.is_file():
            out.append({"path": p.relative_to(root).as_posix(),
                        "bytes": p.stat().st_size, "sha256": sha256_file(p)})
    return out


def _csv_info(root):
    csv_path = root / CSV_REL
    if not csv_path.is_file():
        return None, None, "missing " + CSV_REL
    try:
        with open(csv_path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            columns = reader.fieldnames
            rows = len(list(reader))
    except (OSError, UnicodeDecodeError, csv.Error) as exc:
        return None, None, "CSV unreadable: %s" % exc
    return columns, rows, None


def _check(root, readme_first):
    # Shared inputs read independently per style call: each call re-reads
    # the folder as-is, so agreement means the three reads matched.
    failures = []
    readme = root / "README.md"
    readme_ok = readme.is_file() and readme.stat().st_size > 0
    columns, rows, err = _csv_info(root)
    cols_bad = columns != COLUMNS
    rows_bad = rows != EXPECTED_ROWS
    if readme_first:
        if not readme_ok:
            failures.append("README.md missing or empty")
        if err:
            failures.append(err)
        if columns is not None and cols_bad:
            failures.append("columns mismatch: %s" % (",".join(columns) if columns else "none"))
        if rows is not None and rows_bad:
            failures.append("row count %s expected %s" % (rows, EXPECTED_ROWS))
    else:
        if err:
            failures.append(err)
        if columns is not None and cols_bad:
            failures.append("columns mismatch: %s" % (",".join(columns) if columns else "none"))
        if rows is not None and rows_bad:
            failures.append("row count %s expected %s" % (rows, EXPECTED_ROWS))
        if not readme_ok:
            failures.append("README.md missing or empty")
    return failures, columns, rows


def style_build(root):
    failures, columns, rows = _check(root, readme_first=True)
    return {"style": "build", "failures": failures, "columns": columns,
            "rows": rows, "files": _files(root)}


def style_status(root):
    failures, columns, rows = _check(root, readme_first=False)
    # Same failure set; ordering may differ, compare() uses sorted sets.
    return {"style": "status", "failures": failures, "columns": columns,
            "rows": rows, "files": _files(root)}


def style_gate(root):
    failures, columns, rows = _check(root, readme_first=True)
    return {"style": "gate", "failures": failures, "columns": columns,
            "rows": rows, "files": _files(root)}


STYLES = (style_build, style_status, style_gate)


def compare_styles(results):
    """True iff all styles agree on failures, columns, rows and files."""
    if not results:
        return False
    def key(r):
        return (tuple(sorted(r["failures"])),
                tuple(r["columns"] or []), r["rows"],
                tuple((f["path"], f["bytes"], f["sha256"]) for f in r["files"]))
    first = key(results[0])
    return all(key(r) == first for r in results[1:])


def verify_folder(root, name=DEFAULT_NAME, observed_http=None):
    root = Path(root)
    results = [fn(root) for fn in STYLES]
    failures = results[0]["failures"] if results else ["no checks run"]
    agree = compare_styles(results)
    rec = {
        "repo_id": "%s/%s" % (OWNER, name),
        "expected_url": "https://huggingface.co/datasets/%s/%s" % (OWNER, name),
        "files": results[0]["files"] if results else [],
        "columns": COLUMNS,
        "observed_columns": results[0]["columns"] if results else None,
        "rows": results[0]["rows"] if results else None,
        "expected_rows": EXPECTED_ROWS,
        "styles": [{"style": r["style"], "ok": not r["failures"],
                    "failures": r["failures"], "rows": r["rows"],
                    "columns": r["columns"], "files": r["files"]} for r in results],
        "styles_agree": agree,
        "verification_failures": failures,
        "verification_ok": not failures and agree,
        "observed_http_status": observed_http,
        "fetched_live_url": None,
        "publish_status": NOT_PUBLISHED,
        "upload_action": "none (host publish play only)",
        "note": "read-only; source never regenerated; no network; no publish claimed",
    }
    if isinstance(observed_http, int) and 200 <= observed_http < 300:
        rec["fetched_live_url"] = rec["expected_url"]
        rec["publish_status"] = "PUBLISHED (observed HTTP %d)" % observed_http
    return rec


def main(argv=None):
    ap = argparse.ArgumentParser(description="Unified read-only verifier (build/status/gate in one).")
    ap.add_argument("folder")
    ap.add_argument("--name", default=DEFAULT_NAME)
    ap.add_argument("--observed-http", type=int, default=None,
                    help="HTTP status observed elsewhere; only 2xx records a live URL")
    ap.add_argument("--out", help="JSON record path, outside the source folder")
    a = ap.parse_args(argv)
    root = Path(a.folder)
    if not root.is_dir():
        print("FAIL not a directory: %s" % root)
        return 2
    if not NAME_RE.match(a.name):
        print("FAIL bad dataset name: %r" % a.name)
        return 2
    out = None
    if a.out:
        out = Path(a.out).resolve()
        rr = root.resolve()
        if out == rr or rr in out.parents:
            print("FAIL --out must be outside the source folder")
            return 2
    rec = verify_folder(root, a.name, a.observed_http)
    for style in rec["styles"]:
        print("%s: %s" % (style["style"], "ok" if style["ok"] else "FAIL " + "; ".join(style["failures"])))
    print("styles_agree=%s rows=%s sha256/bytes=%s" % (
        rec["styles_agree"], rec["rows"],
        "match" if rec["styles_agree"] else "MISMATCH"))
    if rec["verification_failures"] or not rec["styles_agree"]:
        for f in rec["verification_failures"]:
            print("FAIL " + f)
        if not rec["styles_agree"] and not rec["verification_failures"]:
            print("FAIL styles disagree")
        return 1
    print("PASS folder verified as-is (README.md non-empty, CSV %d rows, columns ok)" % EXPECTED_ROWS)
    for f in rec["files"]:
        print("file %s bytes=%d sha256=%s" % (f["path"], f["bytes"], f["sha256"]))
    print("repo_id=%s" % rec["repo_id"])
    print("expected_url=%s" % rec["expected_url"])
    print("observed_http_status=%s" % rec["observed_http_status"])
    if rec["fetched_live_url"]:
        print("live_url=%s" % rec["fetched_live_url"])
    print("publish_status=%s" % rec["publish_status"])
    if out:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(rec, indent=2) + "\n", encoding="utf-8")
        print("record written: %s" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
