#!/usr/bin/env python3
"""Offline self-test for hf-upload-asis/upload.py (incl. --fetch-only).

No network beyond a local 127.0.0.1 http.server mock; synthetic temp
files only; throwaway token string invented here. Exits 0 only if all pass.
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
        self.send_response(STATE["put_status"]); self.end_headers(); self.wfile.write(b"{}")
    def do_GET(self):
        self.send_response(STATE["get_status"]); self.end_headers(); self.wfile.write(b"ok")
    def log_message(self, *args):
        pass


class FakeUrlopen:
    def __init__(self, base):
        self.base = base
    def __call__(self, req, timeout=None):
        url = req.full_url if hasattr(req, "full_url") else req
        if url.startswith(up.COMMIT_URL):
            url = self.base + "/commit"
        elif url.startswith(up.LIVE_URL):
            url = self.base + "/live"
        new = urllib.request.Request(url, data=getattr(req, "data", None), method=getattr(req, "method", "GET"))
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
    (root / "data" / "herdr_5799_repro_checklist.csv").write_bytes(("\n".join(rows) + "\n").encode())


def snapshot(root):
    snap = {}
    for p in sorted(root.rglob("*")):
        if p.is_file():
            raw = p.read_bytes()
            snap[p.relative_to(root).as_posix()] = (len(raw), hashlib.sha256(raw).hexdigest(), raw)
    return snap


def main():
    server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d" % server.server_address[1]
    fake = FakeUrlopen(base)
    # patch the module default opener path used by fetch_only/run via explicit opener in API tests;
    # CLI tests patch urllib.request.urlopen temporarily.
    orig_urlopen = up.urllib.request.urlopen
    try:
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "src"; make_source(src)
            before = snapshot(src)
            check("repo constant", up.REPO_ID == "hivepunk-864-6951a40d/herdr-5799-dataset")
            # dry run
            STATE["put_body"] = None
            code, rec = up.run(src, token=None, dry_run=True, opener=fake)
            check("dry run exit0", code == 0)
            check("dry run sends nothing", STATE["put_body"] is None)
            check("dry run NOT PUBLISHED", rec["publish_status"] == up.NOT_PUBLISHED and rec["fetched_live_url"] is None)
            check("dry run source identical", snapshot(src) == before)
            # live 2xx
            STATE["put_status"] = 200; STATE["get_status"] = 200; STATE["put_body"] = None
            code, rec = up.run(src, token="test-throwaway", dry_run=False, opener=fake)
            check("live 2xx exit0+published", code == 0 and rec["publish_status"].startswith("PUBLISHED") and rec["observed_http_status"] == 200)
            check("live payload+auth", bool(STATE["put_body"]) and STATE.get("auth") == "Bearer test-throwaway" and b'"encoding": "base64"' in STATE["put_body"])
            check("live source identical", snapshot(src) == before)
            # live fetch 404
            STATE["get_status"] = 404
            code, rec = up.run(src, token="test-throwaway", dry_run=False, opener=fake)
            check("fetch404 exit1 NOT PUBLISHED", code == 1 and rec["publish_status"] == up.NOT_PUBLISHED and rec["observed_http_status"] == 404)
            # missing token
            STATE["put_body"] = None
            code, rec = up.run(src, token=None, dry_run=False, opener=fake)
            check("missing token exit2 nothing sent", code == 2 and STATE["put_body"] is None)
            # NEW: fetch-only 200 (no token, no PUT)
            STATE["get_status"] = 200; STATE["put_body"] = None
            code, rec = up.run(src, token=None, dry_run=True, opener=fake, fetch_only_mode=True)
            check("fetch-only 200 published", code == 0 and rec["fetch_only"] is True and rec["publish_status"].startswith("PUBLISHED") and rec["fetched_live_url"] == up.LIVE_URL)
            check("fetch-only sends no PUT", STATE["put_body"] is None)
            check("fetch-only source identical", snapshot(src) == before)
            # NEW: fetch-only 500
            STATE["get_status"] = 500
            code, rec = up.run(src, token=None, opener=fake, fetch_only_mode=True)
            check("fetch-only 500 NOT PUBLISHED", code == 1 and rec["publish_status"] == up.NOT_PUBLISHED and rec["observed_http_status"] == 500 and rec["fetched_live_url"] is None)
            # NEW: CLI fetch-only + record-out (outside source)
            STATE["get_status"] = 200; STATE["put_body"] = None
            rec_out = Path(tmp) / "record.json"
            up.urllib.request.urlopen = fake
            try:
                buf = io.StringIO()
                with redirect_stdout(buf):
                    cli = up.main(["--source", str(src), "--fetch-only", "--record-out", str(rec_out)])
            finally:
                up.urllib.request.urlopen = orig_urlopen
            out = buf.getvalue()
            check("cli fetch-only exit0", cli == 0 and "fetch_only=True" in out and "publish_status=PUBLISHED (observed HTTP 200)" in out)
            check("cli fetch-only no PUT", STATE["put_body"] is None)
            saved = json.loads(rec_out.read_text()) if rec_out.is_file() else {}
            check("record-out json", saved.get("observed_http_status") == 200 and saved.get("fetched_live_url") == up.LIVE_URL and any(f["path"] == "data/herdr_5799_repro_checklist.csv" for f in saved.get("files", [])))
            check("cli fetch-only source identical", snapshot(src) == before)
            # NEW: record-out inside source refused exit2, nothing written, no fetch PUT
            inside = src / "record.json"
            check("record_inside_source helper", up.record_inside_source(inside, src) is True and up.record_inside_source(rec_out, src) is False)
            buf = io.StringIO()
            with redirect_stdout(buf):
                cli = up.main(["--source", str(src), "--fetch-only", "--record-out", str(inside)])
            check("record-out inside source exit2", cli == 2 and not inside.exists())
            check("record refusal source identical", snapshot(src) == before)
            # NEW: fetch-only + no-dry-run mutually exclusive
            buf = io.StringIO()
            with redirect_stdout(buf):
                cli = up.main(["--source", str(src), "--fetch-only", "--no-dry-run"])
            check("fetch-only+live refused exit2", cli == 2)
            # bad source
            bad = Path(tmp) / "bad"; bad.mkdir(); (bad / "data").mkdir()
            buf = io.StringIO()
            with redirect_stdout(buf):
                cli = up.main(["--source", str(bad)])
            check("missing README refused exit2", cli == 2)
    finally:
        up.urllib.request.urlopen = orig_urlopen
        server.shutdown()
    print("NOTE synthetic temp files and local mock server only; no real network, token, upload or publish claimed")
    print("NOTE real source folder and real live HTTP status are untested here")
    print("--- %d failure(s) ---" % len(FAIL))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
