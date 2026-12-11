#!/usr/bin/env python3
"""As-is dataset uploader for hivepunk-864-6951a40d/herdr-5799-dataset. Stdlib only.

Reads a source folder exactly as it is (README.md plus files under
data/) and uploads those bytes UNCHANGED to the Hugging Face Hub
dataset through the HTTP commit API. It never regenerates, edits or
writes into the source folder, and it reads the token only from the
environment variable HF_TOKEN (never from a file or the command line).

Default is a DRY RUN: nothing is sent, only path/bytes/sha256 of each
file and the target repo are printed. A live upload needs both HF_TOKEN
set and --no-dry-run; otherwise a live request is refused (exit 2).

--fetch-only sends no upload and needs no token: it collects the source
as-is, GETs the live dataset URL, and records the observed HTTP status.

After an upload (or in fetch-only mode) the dataset counts as PUBLISHED
only when the observed fetch status is 2xx; anything else (404, 5xx,
no fetch) is NOT PUBLISHED.

--record-out PATH writes the JSON record to PATH (outside --source;
a path inside or equal to --source is refused exit 2 before any
network call, so the source can never be written into).

Usage:
  python3 upload.py --source DIR                                  # dry run
  HF_TOKEN=... python3 upload.py --source DIR --no-dry-run        # upload
  python3 upload.py --source DIR --fetch-only --record-out R.json # verify

Exit codes: 0 ok, 1 upload or fetch failed (NOT PUBLISHED), 2 refusal
(missing token for a live run, bad/insufficient source, bad args).

This is an uploader/verifier; the host publish play is what actually
publishes. Do not treat a dry run as a publication.
"""
import argparse
import hashlib
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

REPO_ID = "hivepunk-864-6951a40d/herdr-5799-dataset"
LIVE_URL = "https://huggingface.co/datasets/" + REPO_ID
COMMIT_URL = "https://huggingface.co/api/datasets/" + REPO_ID + "/commit/main"
TOKEN_ENV = "HF_TOKEN"
NOT_PUBLISHED = "NOT PUBLISHED"
SKIP_TOP = {"README.md", "data"}


def _resolve(opener):
    # Resolve at call time, not definition time, so tests/hosts that
    # patch urllib.request.urlopen after import are honoured. An
    # explicit opener is always used as-is.
    return opener if opener is not None else urllib.request.urlopen


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def collect_files(source):
    """Return [(relpath, raw_bytes)] read as-is from README.md and data/. Raises ValueError on a bad source."""
    src = Path(source)
    if not src.is_dir():
        raise ValueError("not a directory: %s" % src)
    top = sorted(p.name for p in src.iterdir())
    extra = [n for n in top if n not in SKIP_TOP]
    if extra:
        raise ValueError("unexpected top-level entries: %s" % ", ".join(extra))
    readme = src / "README.md"
    if not readme.is_file() or readme.stat().st_size == 0:
        raise ValueError("README.md missing or empty")
    data = src / "data"
    if not data.is_dir():
        raise ValueError("data/ missing")
    out = []
    for p in sorted(src.rglob("*")):
        if p.is_file():
            out.append((p.relative_to(src).as_posix(), p.read_bytes()))
    if not out:
        raise ValueError("no files found")
    return out


def describe(files):
    return [{"path": r, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()} for r, raw in files]


def build_commit_payload(files, summary="Upload dataset as-is"):
    import base64
    lines = [json.dumps({"key": "header", "value": {"summary": summary, "description": "uploaded as-is"}})]
    for relpath, raw in files:
        lines.append(json.dumps({"key": "file", "value": {"path": relpath, "encoding": "base64", "content": base64.b64encode(raw).decode("ascii")}}))
    return ("\n".join(lines) + "\n").encode("utf-8")


def _put(url, body, token, opener=None):
    opener = _resolve(opener)
    req = urllib.request.Request(url, data=body, method="PUT")
    req.add_header("Content-Type", "application/x-ndjson")
    req.add_header("Authorization", "Bearer " + token)
    try:
        with opener(req, timeout=60) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()


def fetch_status(url, opener=None):
    opener = _resolve(opener)
    req = urllib.request.Request(url, method="GET")
    try:
        with opener(req, timeout=60) as resp:
            return resp.status, None
    except urllib.error.HTTPError as exc:
        return exc.code, None
    except Exception as exc:
        return None, str(exc)


def _apply_fetch(record, opener):
    opener = _resolve(opener)
    observed, err = fetch_status(LIVE_URL, opener)
    record["observed_http_status"] = observed
    record["fetch_error"] = err
    if err is None and observed is not None and 200 <= observed < 300:
        record["fetched_live_url"] = LIVE_URL
        record["publish_status"] = "PUBLISHED (observed HTTP %d)" % observed
        record["reason"] = "observed HTTP %d is 2xx" % observed
        return 0, record
    record["reason"] = ("fetch error: %s" % err) if err else ("observed HTTP %s is not 2xx" % observed)
    return 1, record


def fetch_only(source, opener=None):
    """No upload, no token: collect as-is, fetch live URL, record status."""
    files = collect_files(source)
    record = {"repo_id": REPO_ID, "live_url": LIVE_URL, "authenticated": False,
              "dry_run": False, "fetch_only": True, "files": describe(files),
              "observed_http_status": None, "fetch_error": None, "fetched_live_url": None,
              "publish_status": NOT_PUBLISHED, "reason": "fetch-only: not fetched yet"}
    return _apply_fetch(record, _resolve(opener))


def run(source, token=None, dry_run=True, opener=None, fetch_only_mode=False):
    if fetch_only_mode:
        return fetch_only(source, _resolve(opener))
    files = collect_files(source)
    record = {"repo_id": REPO_ID, "live_url": LIVE_URL, "authenticated": bool(token),
              "dry_run": bool(dry_run), "fetch_only": False, "files": describe(files),
              "observed_http_status": None, "fetch_error": None, "fetched_live_url": None,
              "publish_status": NOT_PUBLISHED, "reason": "dry run: nothing was sent"}
    if dry_run:
        return 0, record
    if not token:
        record["reason"] = "refused: %s is not set; a live upload needs a token" % TOKEN_ENV
        return 2, record
    status, _ = _put(COMMIT_URL, build_commit_payload(files), token, _resolve(opener))
    if not (200 <= status < 300):
        record["reason"] = "commit API returned HTTP %d; NOT PUBLISHED" % status
        record["observed_http_status"] = status
        return 1, record
    return _apply_fetch(record, _resolve(opener))


def record_inside_source(record_out, source):
    out = Path(record_out).resolve()
    src = Path(source).resolve()
    return out == src or src in out.parents


def write_record(record, record_out):
    p = Path(record_out)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Upload the dataset folder as-is, or fetch-only verify it.")
    ap.add_argument("--source", required=True, help="dataset folder (README.md + data/)")
    ap.add_argument("--no-dry-run", action="store_true", help="actually send; needs " + TOKEN_ENV)
    ap.add_argument("--fetch-only", action="store_true", help="no upload/token; fetch live URL and record observed status")
    ap.add_argument("--record-out", default=None, help="write JSON record here (must be outside --source)")
    a = ap.parse_args(argv)
    if a.fetch_only and a.no_dry_run:
        print("REFUSED: --fetch-only and --no-dry-run are mutually exclusive")
        return 2
    if a.record_out and record_inside_source(a.record_out, a.source):
        print("REFUSED: --record-out must be outside --source")
        return 2
    token = os.environ.get(TOKEN_ENV) or None
    try:
        # Evaluate urllib.request.urlopen HERE, at CLI call time (not
        # at import/definition time via a default argument), so a
        # urlopen patched before main() runs - e.g. the offline mock
        # in self_test.py - is the opener actually used. This is what
        # makes `--fetch-only` exit 0 with observed 200 against the mock.
        opener = urllib.request.urlopen
        code, rec = run(a.source, token=token, dry_run=not a.no_dry_run, fetch_only_mode=a.fetch_only, opener=opener)
    except ValueError as exc:
        print("REFUSED: %s" % exc)
        return 2
    if a.record_out:
        write_record(rec, a.record_out)
    for row in rec["files"]:
        print("file %s bytes=%d sha256=%s" % (row["path"], row["bytes"], row["sha256"]))
    print("repo=%s dry_run=%s fetch_only=%s authenticated=%s" % (rec["repo_id"], rec["dry_run"], rec.get("fetch_only", False), rec["authenticated"]))
    print("observed_http_status=%s" % (rec["observed_http_status"] if rec["observed_http_status"] is not None else "none recorded"))
    print("fetched_live_url=%s" % (rec["fetched_live_url"] or "null"))
    print("publish_status=%s" % rec["publish_status"])
    print("reason=%s" % rec["reason"])
    if a.record_out:
        print("record_out=%s" % Path(a.record_out).resolve())
    return code


if __name__ == "__main__":
    sys.exit(main())
