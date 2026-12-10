#!/usr/bin/env python3
"""Write an ARTIFACTS.md record for herdr-5799-dataset. Stdlib only.

The record is built from file hashes supplied by the caller (e.g. from
verify.py run on the source folder as-is). This module regenerates no
source data, makes no network call, and uploads nothing. Publish status
stays NOT PUBLISHED unless an observed HTTP status supplied by the
caller is 2xx; only then is the expected live URL recorded.

Usage:
  python3 artifacts.py --manifest files.json --observed-http 404 --out ARTIFACTS.md
  python3 artifacts.py --manifest files.json --out ARTIFACTS.md

files.json: a JSON list of {"path": ..., "bytes": int, "sha256": ...}
or an object with a "files" list in that shape (as verify.py writes).
"""
import argparse
import json
import sys
from pathlib import Path

OWNER = "hivepunk-864-6951a40d"
DATASET = "herdr-5799-dataset"
REPO_ID = OWNER + "/" + DATASET
EXPECTED_URL = "https://huggingface.co/datasets/" + REPO_ID
SOURCE = "tools/herdr-5799-dataset"
NOT_PUBLISHED = "NOT PUBLISHED"


def build_record(files, observed_http=None, fetch_error=None):
    """Return an artifacts record dict. observed_http: int|None."""
    norm_files = []
    for f in files or []:
        norm_files.append({
            "path": str(f.get("path", "")),
            "bytes": int(f.get("bytes", 0)),
            "sha256": str(f.get("sha256", "")),
        })
    is_2xx = (isinstance(observed_http, int) and not isinstance(observed_http, bool)
              and 200 <= observed_http < 300)
    if fetch_error:
        reason = "fetch error: %s; only a 2xx fetch counts as published" % fetch_error
    elif observed_http is None:
        reason = "no live fetch recorded; only a 2xx fetch counts as published"
    elif is_2xx:
        reason = "observed HTTP %d is 2xx" % observed_http
    else:
        reason = "observed HTTP %s is not 2xx" % observed_http
    return {
        "repo_id": REPO_ID,
        "expected_url": EXPECTED_URL,
        "source": SOURCE,
        "source_note": "published as-is, no regeneration (when published by the host play)",
        "files": norm_files,
        "observed_http_status": observed_http,
        "fetch_error": fetch_error,
        "fetched_live_url": EXPECTED_URL if is_2xx else None,
        "publish_status": ("PUBLISHED (observed HTTP %d)" % observed_http) if is_2xx else NOT_PUBLISHED,
        "reason": reason,
    }


def render_artifacts_md(record):
    lines = [
        "# Artifacts",
        "",
        "Dataset: " + record["repo_id"],
        "Source: " + record["source"] + " (" + record["source_note"] + ")",
        "Expected URL: " + record["expected_url"],
        "Observed HTTP status: " + (str(record["observed_http_status"])
                                    if record["observed_http_status"] is not None else "none recorded"),
    ]
    if record.get("fetch_error"):
        lines.append("Fetch error: " + str(record["fetch_error"]))
    lines.append("Fetched live URL: " + (record["fetched_live_url"] or "null"))
    lines.append("Publish status: " + record["publish_status"])
    lines.append("Reason: " + record["reason"])
    lines.append("")
    lines.append("Files (as-is hashes supplied by caller):")
    if record["files"]:
        for f in record["files"]:
            lines.append("- %s bytes=%d sha256=%s" % (f["path"], f["bytes"], f["sha256"]))
    else:
        lines.append("- none supplied")
    lines.append("")
    lines.append("Only a 2xx fetch of the live dataset URL counts as published; "
                 "otherwise this record stays NOT PUBLISHED.")
    lines.append("")
    return "\n".join(lines)


def load_files(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(data, dict):
        return data.get("files", [])
    if isinstance(data, list):
        return data
    raise ValueError("manifest must be a list or an object with a files list")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Render ARTIFACTS.md for herdr-5799-dataset.")
    ap.add_argument("--manifest", required=True, help="JSON file with files list (path/bytes/sha256)")
    ap.add_argument("--observed-http", type=int, default=None,
                    help="HTTP status actually observed for the live URL")
    ap.add_argument("--fetch-error", default=None, help="fetch error text, if the fetch failed")
    ap.add_argument("--out", default="ARTIFACTS.md")
    a = ap.parse_args(argv)
    try:
        files = load_files(a.manifest)
    except (OSError, ValueError) as exc:
        print("FAIL cannot read manifest: %s" % exc)
        return 2
    rec = build_record(files, a.observed_http, a.fetch_error)
    Path(a.out).write_text(render_artifacts_md(rec), encoding="utf-8")
    print(render_artifacts_md(rec), end="")
    print("record written: %s" % a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
