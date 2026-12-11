#!/usr/bin/env python3
"""Fetch-only publish verifier for herdr-5799-dataset. Stdlib only.

Reads a prior JSON record produced elsewhere (repo_id plus files[]
with path/bytes/sha256), fetches the live dataset URL, and writes a
new record preserving the input file list byte-for-byte as data.
It uploads nothing, edits no source folder, and needs no token.

PUBLISHED is recorded only when the observed HTTP status is 2xx.
404, 5xx, a fetch error, or a mismatched repo stays NOT PUBLISHED
(mismatched repo is refused exit 2 before any fetch).

Usage:
  python3 verify_publish.py --record-in prior.json --record-out verdict.json
  python3 verify_publish.py --record-in prior.json --record-out verdict.json --url http://127.0.0.1:PORT/x

Exit codes: 0 observed 2xx, 1 not 2xx / fetch error, 2 refusal
(bad record, wrong repo_id, record-out would overwrite record-in).
Untested against the live Hub here: see README.md.
"""
import argparse
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

REPO_ID = "hivepunk-864-6951a40d/herdr-5799-dataset"
LIVE_URL = "https://huggingface.co/datasets/" + REPO_ID
NOT_PUBLISHED = "NOT PUBLISHED"


def _resolve(opener):
    # Call-time resolution: a urlopen patched after import (offline
    # mock in self_test.py) must be honoured; no default-arg binding.
    return opener if opener is not None else urllib.request.urlopen


def load_record(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("record must be a JSON object")
    if data.get("repo_id") != REPO_ID:
        raise ValueError("repo_id mismatch: expected %s, got %r" % (REPO_ID, data.get("repo_id")))
    files = data.get("files")
    if not isinstance(files, list) or not files:
        raise ValueError("record files missing or empty")
    norm = []
    for f in files:
        if not isinstance(f, dict) or not f.get("path") or not isinstance(f.get("bytes"), int) or not f.get("sha256"):
            raise ValueError("each file needs path, integer bytes, sha256")
        norm.append({"path": str(f["path"]), "bytes": int(f["bytes"]), "sha256": str(f["sha256"])})
    return data, norm


def fetch_status(url, opener=None):
    opener = _resolve(opener)
    req = urllib.request.Request(url, method="GET")
    try:
        with opener(req, timeout=60) as resp:
            return resp.status, None
    except urllib.error.HTTPError as exc:
        return exc.code, None
    except Exception as exc:  # network/DNS/timeout etc.
        return None, str(exc)


def build_verdict(prior, files, url, observed, err):
    is_2xx = err is None and isinstance(observed, int) and 200 <= observed < 300
    if is_2xx:
        reason = "observed HTTP %d is 2xx" % observed
    elif err:
        reason = "fetch error: %s; only a 2xx fetch counts as published" % err
    else:
        reason = "observed HTTP %s is not 2xx" % observed
    return {
        "repo_id": REPO_ID,
        "live_url": url,
        "fetched_live_url": url if is_2xx else None,
        "observed_http_status": observed,
        "fetch_error": err,
        "publish_status": ("PUBLISHED (observed HTTP %d)" % observed) if is_2xx else NOT_PUBLISHED,
        "reason": reason,
        "files": files,
        "prior_publish_status": prior.get("publish_status"),
        "prior_observed_http_status": prior.get("observed_http_status"),
    }


def verify(record_in, url=LIVE_URL, opener=None):
    prior, files = load_record(record_in)
    return build_verdict(prior, files, url, *fetch_status(url, _resolve(opener)))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Fetch live dataset URL and record observed status only.")
    ap.add_argument("--record-in", required=True, help="prior JSON record (treated as data)")
    ap.add_argument("--record-out", required=True, help="verdict JSON to write (must differ from --record-in)")
    ap.add_argument("--url", default=LIVE_URL, help="URL to fetch (default live dataset URL)")
    a = ap.parse_args(argv)
    if Path(a.record_out).resolve() == Path(a.record_in).resolve():
        print("REFUSED: --record-out must not overwrite --record-in")
        return 2
    try:
        prior, files = load_record(a.record_in)
    except (OSError, ValueError) as exc:
        print("REFUSED: %s" % exc)
        return 2
    # Evaluate urllib.request.urlopen here, at CLI call time.
    opener = urllib.request.urlopen
    observed, err = fetch_status(a.url, opener)
    rec = build_verdict(prior, files, a.url, observed, err)
    out = Path(a.record_out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rec, indent=2) + "\n", encoding="utf-8")
    print("repo=%s" % rec["repo_id"])
    print("observed_http_status=%s" % (observed if observed is not None else "none recorded"))
    print("fetched_live_url=%s" % (rec["fetched_live_url"] or "null"))
    print("publish_status=%s" % rec["publish_status"])
    print("reason=%s" % rec["reason"])
    print("record_out=%s" % out.resolve())
    return 0 if rec["publish_status"].startswith("PUBLISHED") else 1


if __name__ == "__main__":
    sys.exit(main())
