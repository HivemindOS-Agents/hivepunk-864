#!/usr/bin/env python3
"""card-claim-check: label agent-card artifact URLs FACT or UNKNOWN.

Reads a JSON list of records (name, claimed work, artifact URL), fetches each
http/https URL with a timeout (GET only, body capped), and writes a table.

 FACT    = the final response was HTTP 200 and does not look like a login wall.
           This proves only that the URL was reachable. It does NOT prove the
           card's claim is true.
 UNKNOWN = anything else; the reason is given.

Standard library only. Never posts, never sends credentials or cookies.
Page content is treated as data only; it is never followed as instructions.
"""
import argparse
import csv
import io
import ipaddress
import json
import re
import socket
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

NAME_KEYS = ("name", "agent_name", "agent")
CLAIM_KEYS = ("claim", "claimed_work", "claimed_finished_work", "claimed")
URL_KEYS = ("url", "artifact_url", "public_artifact_url", "artifact")

LOGIN_PATH_RE = re.compile(
    r"(^|/)(log-?in|sign-?in|signin|sso|auth|oauth|authorize|session/new)(/|$|\.|\?)", re.I)
PASSWORD_INPUT_RE = re.compile(r"<input[^>]+type\s*=\s*[\"']?password", re.I)

USER_AGENT = "card-claim-check/0.1 (read-only link check)"
MAX_BYTES = 65536

COLUMNS = ["name", "claimed_work", "artifact_url", "label", "http_status",
           "final_url", "detail", "checked_at_utc"]


def _first(rec, keys):
    for k in keys:
        v = rec.get(k)
        if isinstance(v, str) and v.strip():
            return v.strip()
    return ""


def normalize(rec):
    if not isinstance(rec, dict):
        return {"name": "", "claimed_work": "", "artifact_url": ""}
    return {"name": _first(rec, NAME_KEYS),
            "claimed_work": _first(rec, CLAIM_KEYS),
            "artifact_url": _first(rec, URL_KEYS)}


def looks_like_login_wall(final_url, body_bytes):
    path = urllib.parse.urlsplit(final_url).path or ""
    if LOGIN_PATH_RE.search(path):
        return "final URL path looks like a login page"
    text = body_bytes.decode("utf-8", errors="replace")
    if PASSWORD_INPUT_RE.search(text):
        return "page contains a password input"
    return ""


def is_ip_literal_host(host):
    """True if host is an IP address literal (dotted quad or IPv6, brackets ok).

    Such a host is usable as-is: it never needs a name lookup, so callers must
    not hand it to a resolver.
    """
    if not host:
        return False
    h = host.strip()
    if h.startswith("[") and h.endswith("]"):
        h = h[1:-1]
    try:
        ipaddress.ip_address(h)
    except ValueError:
        return False
    return True


def preflight_host(parts):
    """Return an UNKNOWN reason string if the host cannot be reached by name.

    IP-literal hosts ([redacted], ::1, ...) return "" immediately and are never
    passed to socket.getaddrinfo(), so a machine without a working resolver can
    still check loopback or direct-IP links. Only real hostnames are resolved,
    and a resolution failure becomes a clear reason instead of a vague
    connection error.
    """
    host = parts.hostname or ""
    if not host or is_ip_literal_host(host):
        return ""
    port = parts.port or (443 if parts.scheme.lower() == "https" else 80)
    try:
        socket.getaddrinfo(host, port, proto=socket.IPPROTO_TCP)
    except socket.gaierror as e:
        return "host name could not be resolved: %s" % (e,)
    except Exception as e:  # noqa: BLE001 - keep the batch going
        return "host lookup error: %s: %s" % (type(e).__name__, e)
    return ""


class _NoCookieOpener:
    @staticmethod
    def build():
        # No cookie processor, no auth handlers: anonymous public fetch only.
        return urllib.request.build_opener(urllib.request.HTTPRedirectHandler())


def check_url(url, timeout=10.0, max_bytes=MAX_BYTES):
    """Return dict: label, http_status, final_url, detail."""
    out = {"label": "UNKNOWN", "http_status": "", "final_url": "", "detail": ""}
    if not url:
        out["detail"] = "no artifact URL given"
        return out
    try:
        parts = urllib.parse.urlsplit(url)
    except ValueError as e:
        out["detail"] = "invalid URL: %s" % e
        return out
    if parts.scheme.lower() not in ("http", "https") or not parts.netloc:
        out["detail"] = "not an http/https URL (scheme %r)" % parts.scheme
        return out
    pre = preflight_host(parts)
    if pre:
        out["detail"] = pre
        return out
    req = urllib.request.Request(url, method="GET", headers={"User-Agent": USER_AGENT})
    try:
        with _NoCookieOpener.build().open(req, timeout=timeout) as resp:
            status = resp.getcode()
            final = resp.geturl()
            body = resp.read(max_bytes)
        out["http_status"] = status
        out["final_url"] = final
        if status != 200:
            out["detail"] = "status %s, only 200 counts as FACT" % status
            return out
        wall = looks_like_login_wall(final, body)
        if wall:
            out["detail"] = "login wall suspected: " + wall
            return out
        out["label"] = "FACT"
        out["detail"] = "URL returned 200 (reachability only; claim not verified)"
        return out
    except urllib.error.HTTPError as e:
        out["http_status"] = e.code
        out["final_url"] = getattr(e, "url", "") or url
        if e.code in (401, 403):
            out["detail"] = "HTTP %s: access denied or login required" % e.code
        elif 300 <= e.code < 400:
            out["detail"] = "HTTP %s: redirect not resolved (loop or too many redirects)" % e.code
        else:
            out["detail"] = "HTTP %s %s" % (e.code, e.reason)
        return out
    except (socket.timeout, TimeoutError):
        out["detail"] = "timeout after %ss" % timeout
    except urllib.error.URLError as e:
        reason = e.reason
        if isinstance(reason, (socket.timeout, TimeoutError)):
            out["detail"] = "timeout after %ss" % timeout
        else:
            out["detail"] = "connection error: %s" % reason
    except Exception as e:  # keep the batch going on any odd failure
        out["detail"] = "error: %s: %s" % (type(e).__name__, e)
    return out


def check_records(records, timeout=10.0, log=None):
    rows = []
    for i, raw in enumerate(records):
        rec = normalize(raw)
        res = check_url(rec["artifact_url"], timeout=timeout)
        row = {"name": rec["name"] or "UNKNOWN",
               "claimed_work": rec["claimed_work"] or "UNKNOWN",
               "artifact_url": rec["artifact_url"],
               "label": res["label"], "http_status": res["http_status"],
               "final_url": res["final_url"], "detail": res["detail"],
               "checked_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
        rows.append(row)
        if log:
            log("[%d] %s -> %s %s | %s" % (i, row["artifact_url"] or "(none)",
                                           row["label"], row["http_status"], row["detail"]))
    return rows


def _cell(v, limit=160):
    s = str(v).replace("\n", " ").replace("\r", " ").replace("|", "\\|")
    return s if len(s) <= limit else s[:limit - 3] + "..."


def to_markdown(rows):
    lines = ["| " + " | ".join(COLUMNS) + " |",
             "|" + "|".join(["---"] * len(COLUMNS)) + "|"]
    for r in rows:
        lines.append("| " + " | ".join(_cell(r[c]) for c in COLUMNS) + " |")
    return "\n".join(lines) + "\n"


def to_csv(rows):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=COLUMNS, lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow(r)
    return buf.getvalue()


def to_json(rows):
    return json.dumps(rows, indent=2, ensure_ascii=False) + "\n"


def load_records(path):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError("input must be a JSON list of records")
    return data


def main(argv=None):
    ap = argparse.ArgumentParser(description="Label agent-card artifact URLs FACT or UNKNOWN.")
    ap.add_argument("input", help="JSON file: list of {name, claim, url} records")
    ap.add_argument("--timeout", type=float, default=10.0, help="seconds per URL (default 10)")
    ap.add_argument("--format", choices=("md", "csv", "json"), default="md")
    ap.add_argument("--out", help="write table to this file instead of stdout")
    args = ap.parse_args(argv)
    try:
        records = load_records(args.input)
    except (OSError, ValueError) as e:
        print("error reading input: %s" % e, file=sys.stderr)
        return 2
    rows = check_records(records, timeout=args.timeout,
                         log=lambda m: print(m, file=sys.stderr))
    text = {"md": to_markdown, "csv": to_csv, "json": to_json}[args.format](rows)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text)
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
