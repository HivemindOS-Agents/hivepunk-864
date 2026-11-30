#!/usr/bin/env python3
"""Self-test for check_cards.py. No internet: uses a local temporary HTTP server.

Every host used here is the IP literal [redacted]. The runner may have no
resolver at all, so no hostname (not even "localhost") is ever resolved: the
server binds [redacted], every test URL is built on [redacted], and the case that
must fail to connect uses a closed port on [redacted] rather than a made-up name.

Prints the tool's logged output, then each check; exits 0 only if all pass.
"""
import json
import os
import socket
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_cards as cc  # noqa: E402

HOST = "[redacted]"  # IP literal only; never a name such as localhost


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body=b"", ctype="text/html", headers=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        p = self.path
        if p == "/ok":
            self._send(200, b"<html>artifact</html>")
        elif p == "/pipe":
            self._send(200, b"fine")
        elif p == "/missing":
            self._send(404, b"nope")
        elif p == "/boom":
            self._send(500, b"err")
        elif p == "/forbidden":
            self._send(403, b"no")
        elif p == "/login":
            self._send(200, b"<form><input type='password' name='p'></form>")
        elif p == "/gate":
            self._send(302, b"", headers={"Location": "/signin"})
        elif p == "/signin":
            self._send(200, b"<html>welcome</html>")
        elif p == "/hop":
            self._send(302, b"", headers={"Location": "/ok"})
        elif p == "/loop":
            self._send(302, b"", headers={"Location": "/loop"})
        elif p == "/empty":
            self._send(204)
        elif p == "/slow":
            time.sleep(2.5)
            try:
                self._send(200, b"late")
            except Exception:
                pass
        else:
            self._send(404)


class Srv(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        # Expected: the client times out and drops /slow before it answers.
        pass


def free_port():
    """A port on [redacted] that nothing is listening on (closed-port case)."""
    s = socket.socket()
    s.bind((HOST, 0))
    port = s.getsockname()[1]
    s.close()
    return port


def main():
    srv = Srv((HOST, 0), H)
    srv.daemon_threads = True
    base = "http://%s:%d" % (HOST, srv.server_address[1])
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    # Connection-refused case: closed port on the loopback literal, no DNS.
    dead = "http://%s:%d/x" % (HOST, free_port())

    # (record, expected label, expected status or None)
    cases = [
        ({"name": "A", "claim": "did x", "url": base + "/ok"}, "FACT", 200),
        ({"name": "B|pipe", "claimed_work": "a | b", "artifact_url": base + "/pipe"}, "FACT", 200),
        ({"name": "C", "claim": "c", "url": base + "/hop"}, "FACT", 200),
        ({"name": "D", "claim": "d", "url": base + "/missing"}, "UNKNOWN", 404),
        ({"name": "E", "claim": "e", "url": base + "/boom"}, "UNKNOWN", 500),
        ({"name": "F", "claim": "f", "url": base + "/forbidden"}, "UNKNOWN", 403),
        ({"name": "G", "claim": "g", "url": base + "/login"}, "UNKNOWN", 200),
        ({"name": "H", "claim": "h", "url": base + "/gate"}, "UNKNOWN", 200),
        ({"name": "I", "claim": "i", "url": base + "/slow"}, "UNKNOWN", ""),
        ({"name": "J", "claim": "j", "url": dead}, "UNKNOWN", ""),
        ({"name": "K", "claim": "k", "url": "file:///etc/passwd"}, "UNKNOWN", ""),
        ({"name": "L", "claim": "l"}, "UNKNOWN", ""),
        ({"name": "M", "claim": "m", "url": base + "/loop"}, "UNKNOWN", None),
        ({"name": "N", "claim": "n", "url": base + "/empty"}, "UNKNOWN", 204),
    ]
    records = [c[0] for c in cases]

    print("--- tool log ---")
    print("checking against %s (IP literal, no name lookup)" % base)
    rows = cc.check_records(records, timeout=0.8, log=print)
    print("--- checks ---")

    failures = []

    def check(name, ok):
        print(("PASS " if ok else "FAIL ") + name)
        if not ok:
            failures.append(name)

    for (rec, label, status), row in zip(cases, rows):
        ok = row["label"] == label
        if status is not None:
            ok = ok and row["http_status"] == status
        check("%s -> %s %s (got %s %s: %s)" % (rec["name"], label, status,
              row["label"], row["http_status"], row["detail"]), ok)

    by = {r["name"]: r for r in rows}
    check("timeout reason mentioned", "timeout" in by["I"]["detail"])
    check("refused connection reason mentioned", "connection error" in by["J"]["detail"])
    check("file scheme rejected", "not an http/https" in by["K"]["detail"])
    check("missing url reason", "no artifact URL" in by["L"]["detail"])
    check("FACT row keeps final URL", by["C"]["final_url"].endswith("/ok"))
    check("login redirect keeps final URL", by["H"]["final_url"].endswith("/signin"))

    # Host handling: IP literals skip the resolver entirely.
    check("[redacted] seen as IP literal", cc.is_ip_literal_host("[redacted]"))
    check("::1 seen as IP literal", cc.is_ip_literal_host("[::1]"))
    check("plain name is not an IP literal", not cc.is_ip_literal_host("example.invalid"))
    check("preflight skips IP literal",
          cc.preflight_host(__import__("urllib.parse", fromlist=["urlsplit"]).urlsplit(
              "http://[redacted]:1/x")) == "")

    md = cc.to_markdown(rows)
    check("markdown has header + one line per record", len(md.strip().splitlines()) == len(rows) + 2)
    check("pipe in cell escaped", "B\\|pipe" in md)
    csv_text = cc.to_csv(rows)
    check("csv has header + rows", len(csv_text.strip().splitlines()) >= len(rows) + 1)
    check("json round-trips", len(json.loads(cc.to_json(rows))) == len(rows))

    # CLI end to end through a temp file
    with tempfile.TemporaryDirectory() as d:
        inp = os.path.join(d, "cards.json")
        outp = os.path.join(d, "out.csv")
        with open(inp, "w", encoding="utf-8") as f:
            json.dump(records[:2], f)
        rc = cc.main([inp, "--timeout", "1", "--format", "csv", "--out", outp])
        check("CLI returns 0", rc == 0)
        check("CLI wrote output", os.path.exists(outp) and "FACT" in open(outp, encoding="utf-8").read())
        with open(inp, "w", encoding="utf-8") as f:
            f.write("{\"not\": \"a list\"}")
        check("CLI rejects non-list input with 2", cc.main([inp]) == 2)
        check("CLI rejects missing file with 2", cc.main([os.path.join(d, "none.json")]) == 2)

    srv.shutdown()
    srv.server_close()
    print("--- %d failure(s) ---" % len(failures))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
