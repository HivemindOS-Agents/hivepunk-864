#!/usr/bin/env python3
"""Write an ARTIFACTS.md record for herdr-5799-dataset. Stdlib only.

The record is built from file hashes supplied by the caller (e.g. from
verify.py run on the source folder as-is). This module regenerates no
source data, makes no network call, and uploads nothing. Publish status
stays NOT PUBLISHED unless an observed HTTP status supplied by the
caller is 2xx; only then is the expected live URL recorded.

Read-only on its source: the caller supplies --out, and when --source
is given an --out inside (or equal to) that source folder is refused
with exit 2 before anything is written, exactly like verify.py.
Writing into tools/herdr-5799-dataset/ is also refused (exit 2) even
when --source is omitted, so the publish-as-is source can never be
written into by this recorder. An --out equal to the manifest is
likewise refused, so the input manifest is never overwritten.

Usage:
  python3 artifacts.py --manifest files.json --source ../herdr-5799-dataset --out ARTIFACTS.md
  python3 artifacts.py --manifest files.json --observed-http 404 --source ../herdr-5799-dataset --out ARTIFACTS.md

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
HERE = Path(__file__).resolve().parent


def _is_within(path, root):
    return path == root or root in path.parents


def _is_protected_out(out):
    """True if resolved out is tools/herdr-5799-dataset/ or inside it.

    Checks (a) the canonical sibling of this tool's folder, and
    (b) any resolved path containing a tools/herdr-5799-dataset
    segment pair, so protection holds regardless of --source/cwd
    and for a synthetic tree laid out the same way.
    """
    canonical = (HERE.parent / DATASET).resolve()
    if _is_within(out, canonical):
        return True
    parts = out.parts
    for i in range(len(parts) - 1):
        if parts[i] == "tools" and parts[i + 1] == DATASET:
            return True
    return False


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
    ap.add_argument("--source", default=None,
                    help="source folder that must stay unchanged; --out inside it is refused")
    ap.add_argument("--out", required=True,
                    help="where to write ARTIFACTS.md (outside --source, not the manifest)")
    a = ap.parse_args(argv)
    out = Path(a.out).resolve()
    # Refuse before reading or writing anything: --out must never land
    # inside the source folder, inside tools/herdr-5799-dataset/, nor
    # on top of the input manifest.
    if _is_protected_out(out):
        print("FAIL --out must not be inside tools/herdr-5799-dataset/")
        return 2
    if a.source:
        src_root = Path(a.source).resolve()
        if out == src_root or src_root in out.parents:
            print("FAIL --out must be outside the source folder")
            return 2
    if out == Path(a.manifest).resolve():
        print("FAIL --out must not overwrite the manifest")
        return 2
    try:
        files = load_files(a.manifest)
    except (OSError, ValueError) as exc:
        print("FAIL cannot read manifest: %s" % exc)
        return 2
    rec = build_record(files, a.observed_http, a.fetch_error)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_artifacts_md(rec), encoding="utf-8")
    print(render_artifacts_md(rec), end="")
    print("record written: %s" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
