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

Fetching goes through the module-level name ``urlopen`` so tests can
monkeypatch it with a fake in-process opener. There is deliberately no DNS
preflight: no getaddrinfo call is made anywhere in this module, so a machine
without a resolver can still run the tool (and its self-test) - an
unresolvable host simply surfaces as a connection error from the fetch.
"""
import argparse
import csv
import io
import ipaddress
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

# Patchable seam: tests replace check_cards.urlopen with a fake opener.
urlopen = urllib.request.urlopen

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


def _parse_ipv4_part(p):
    """Parse one inet_aton / WHATWG-style IPv4 component, or return None.

    Accepts decimal, 0x hex, 0o/leading-0 octal and 0b binary, an optional
    leading '+', underscores between digits, and surrounding spaces. A
    leading-zero part containing 8 or 9 (e.g. 08, 09, 018) is read as
    decimal: the old code passed it to int(p, 8), which raised ValueError
    and made the whole 4-part literal return False. That was the red line.
    """
    s = str(p).strip()
    if not s:
        return None
    if s.startswith("+"):
        s = s[1:].strip()
    if not s:
        return None
    low = s.lower()
    # Underscores are only separators between digits (Python int style).
    if "_" in s:
        if s.startswith("_") or s.endswith("_") or "__" in s:
            return None
        s = s.replace("_", "")
        low = s.lower()
    try:
        if low.startswith("0x"):
            return int(s, 16) if len(s) > 2 and all(
                c in "0123456789abcdefABCDEF" for c in s[2:]) else None
        if low.startswith("0o"):
            return int(s, 8) if len(s) > 2 and all(
                c in "01234567" for c in s[2:]) else None
        if low.startswith("0b"):
            return int(s, 2) if len(s) > 2 and all(
                c in "01" for c in s[2:]) else None
        if not s.isdigit():
            return None
        if len(s) > 1 and s.startswith("0"):
            try:
                return int(s, 8)
            except ValueError:
                # Contains 8/9, so it cannot be octal; read as decimal.
                return int(s, 10)
        return int(s, 10)
    except ValueError:
        return None


def _ipv4_shorthand(h):
    """True for inet_aton-style IPv4 forms ipaddress rejects: 127.1, 2130706433,
    0x7f.1, 0177.0.0.1, 08.0.0.1, [redacted], etc. Pure parsing; no socket/DNS."""
    s = str(h).strip().rstrip(".")
    if not s:
        return False
    parts = s.split(".")
    if not (1 <= len(parts) <= 4):
        return False
    vals = []
    for p in parts:
        v = _parse_ipv4_part(p)
        if v is None:
            return False
        vals.append(v)
    # Last part may encode more than one octet in short forms.
    limits = {1: 0xFFFFFFFF, 2: 0xFFFFFF, 3: 0xFFFF, 4: 0xFF}
    if any(v > 0xFF for v in vals[:-1]):
        return False
    return vals[-1] <= limits[len(vals)]


def is_ip_literal_host(host):
    """True if host is an IP address literal (dotted quad or IPv6, brackets ok).

    Handles the forms a URL netloc can carry: optional brackets, an optional
    :port after a bracketed or single-colon host, a trailing dot, an IPv6
    %zone suffix, and short-form IPv4. Plain hostnames return False.
    """
    if not host:
        return False
    h = str(host).strip()
    if not h:
        return False
    if h.startswith("["):
        end = h.find("]")
        if end == -1:
            return False
        h = h[1:end].strip()  # anything after ']' is a :port, ignored
    elif h.count(":") == 1:
        head, _, tail = h.rpartition(":")
        if tail.strip().isdigit():
            h = head
    h = h.strip().rstrip(".")
    if "%" in h:  # IPv6 zone id, e.g. fe80::1%eth0
        h = h.split("%", 1)[0]
    if not h:
        return False
    try:
        ipaddress.ip_address(h)
        return True
    except ValueError:
        return _ipv4_shorthand(h)


def preflight_host(parts):
    """Neutralized: always return '' and never resolve anything.

    Kept only for backward compatibility with callers/tests that know this
    name. It performs no DNS or socket work at all; the fetch itself reports
    any connection failure as UNKNOWN.
    """
    return ""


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
    req = urllib.request.Request(url, method="GET", headers={"User-Agent": USER_AGENT})
    try:
        with urlopen(req, timeout=timeout) as resp:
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
    except TimeoutError:
        out["detail"] = "timeout after %ss" % timeout
    except urllib.error.URLError as e:
        reason = e.reason
        if isinstance(reason, TimeoutError):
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
