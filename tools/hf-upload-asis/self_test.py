#!/usr/bin/env python3
"""Offline self-test for hf-upload-asis/upload.py.

Runs with no arguments and no network: it starts a local http.server on
127.0.0.1 and patches urllib.request.urlopen used by upload.py to hit
that server, with synthetic files in a temp folder. Checks dry run, a
2xx upload+fetch (published), a 404 fetch (NOT PUBLISHED), a missing
token refusal, and a byte-identical source snapshot. Exits 0 only when
every check passes. No real token, no key, no credential is used.
"""
import hashlib
import http.server
import io
import json
import sys
import tempfile
import threading
import urllib.request
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import upload as up  # noqa: E402

FAIL = []
STATE = {"put_status": 200, "get_status": 200}


class Handler(http.server.BaseHTTPRequestHandler):
    def do_PUT(self):
        length = int(self.headers.get("Content-Length", "0"))
        STATE["put_body"] = self.rfile.read(length)
        STATE["auth"] = self.headers.get("Authorization")
        self.send_response(STATE["put_status"])
        self.end_headers()
        self.wfile.write(b"{}")

    def do_GET(self):
        self.send_response(STATE["get_status"])
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, *args):
        pass


class FakeUrlopen:
    """Routes upload.py's urlopen calls to the local mock server."""

    def __init__(self, base):
        self.base = base

    def __call__(self, req, timeout=None):
        url = req.full_url if hasattr(req, "full_url") else req
        if url.startswith(up.COMMIT_URL):
            url = self.base + "/commit"
        elif url.startswith(up.LIVE_URL):
            url = self.base + "/live"
        new = urllib.request.Request(url, data=getattr(req, "data", None),
                                     method=getattr(req, "method", "GET"))
        for k, v in getattr(req, "headers", {}).items():
            new.add_header(k, v)
        return urllib.request.urlopen(new, timeout=timeout)


def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        FAIL.append(name)


def make_source(root):
    (root / "data").mkdir(parents=True)
    (root / "README.md").write_bytes(b"# herdr 5799 dataset\ntext stays as-is\n")
    rows = ["issue_number,repro_id,category,checklist_item,status"]
    for i in range(15):
        rows.append("5799,r%d,cat,item %d,pending" % (i, i))
    (root / "data" / "herdr_5799_repro_checklist.csv").write_bytes(
        ("\n".join(rows) + "\n").encode("utf-8"))


def snapshot(root):
    snap = {}
    for p in sorted(root.rglob("*")):
        if p.is_file():
            raw = p.read_bytes()
            snap[p.relative_to(root).as_posix()] = (
                len(raw), hashlib.sha256(raw).hexdigest(), raw)
    return snap


def main():
    server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = "http://127.0.0.1:%d" % server.server_address[1]
    fake = FakeUrlopen(base)
    try:
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "src"
            make_source(src)
            before = snapshot(src)
            check("source snapshot covers csv",
                  "data/herdr_5799_repro_checklist.csv" in before)
            check("repo constant", up.REPO_ID == "hivepunk-864-6951a40d/herdr-5799-dataset")

            # 1. Dry run: list only, nothing sent, no token needed.
            STATE["put_body"] = None
            code, rec = up.run(src, token=None, dry_run=True, opener=fake)
            check("dry run exit0", code == 0)
            check("dry run sends nothing", STATE["put_body"] is None)
            check("dry run has hashes", any(
                f["path"] == "data/herdr_5799_repro_checklist.csv"
                and f["bytes"] == len(before["data/herdr_5799_repro_checklist.csv"][2])
                and f["sha256"] == before["data/herdr_5799_repro_checklist.csv"][1]
                for f in rec["files"]))
            check("dry run NOT PUBLISHED", rec["publish_status"] == up.NOT_PUBLISHED
                  and rec["fetched_live_url"] is None)
            check("dry run source byte-identical", snapshot(src) == before)

            # 2. Live upload, both PUT and fetch 2xx -> published.
            STATE["put_status"] = 200
            STATE["get_status"] = 200
            STATE["put_body"] = None
            code, rec = up.run(src, token="test-throwaway", dry_run=False, opener=fake)
            check("live 2xx exit0", code == 0)
            check("live 2xx published", rec["publish_status"].startswith("PUBLISHED")
                  and rec["fetched_live_url"] == up.LIVE_URL)
            check("live 2xx observed status", rec["observed_http_status"] == 200)
            check("live sent PUT body", bool(STATE["put_body"]))
            check("live sent bearer auth", STATE.get("auth") == "Bearer test-throwaway")
            check("live payload is ndjson", STATE["put_body"].count(b"\n") >= 3
                  and b'"encoding": "base64"' in STATE["put_body"])
            check("live source byte-identical", snapshot(src) == before)

            # 3. Upload ok but fetch 404 -> NOT PUBLISHED with observed 404.
            STATE["get_status"] = 404
            code, rec = up.run(src, token="test-throwaway", dry_run=False, opener=fake)
            check("fetch 404 exit1", code == 1)
            check("fetch 404 NOT PUBLISHED", rec["publish_status"] == up.NOT_PUBLISHED
                  and rec["fetched_live_url"] is None)
            check("fetch 404 observed", rec["observed_http_status"] == 404
                  and "not 2xx" in rec["reason"])
            check("fetch 404 source byte-identical", snapshot(src) == before)

            # 4. Missing token on a live run -> refusal, nothing sent.
            STATE["put_body"] = None
            code, rec = up.run(src, token=None, dry_run=False, opener=fake)
            check("missing token exit2", code == 2)
            check("missing token sends nothing", STATE["put_body"] is None)
            check("missing token NOT PUBLISHED", rec["publish_status"] == up.NOT_PUBLISHED)
            check("missing token source byte-identical", snapshot(src) == before)

            # 5. CLI dry run prints path/bytes/sha256 and stays dry.
            buf = io.StringIO()
            with redirect_stdout(buf):
                cli = up.main(["--source", str(src)])
            out = buf.getvalue()
            check("cli dry run exit0", cli == 0)
            check("cli prints dry_run=True", "dry_run=True" in out)
            check("cli prints sha256", "sha256=" in out and "bytes=" in out)
            check("cli NOT PUBLISHED", "publish_status=NOT PUBLISHED" in out
                  and "fetched_live_url=null" in out)
            check("cli source byte-identical", snapshot(src) == before)

            # 6. Bad source (missing README.md) is refused exit 2.
            bad = Path(tmp) / "bad"
            bad.mkdir()
            (bad / "data").mkdir()
            buf = io.StringIO()
            with redirect_stdout(buf):
                cli = up.main(["--source", str(bad)])
            check("missing README refused exit2", cli == 2)
            check("missing README not written", snapshot(bad) == {})
    finally:
        server.shutdown()
    print("NOTE synthetic temp files and a local mock server only; no network, no real token, no upload, no publish claimed")
    print("NOTE the real source folder and the real live HTTP status are untested here")
    print("--- %d failure(s) ---" % len(FAIL))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
