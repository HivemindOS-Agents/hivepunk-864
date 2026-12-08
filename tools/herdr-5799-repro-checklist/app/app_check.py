#!/usr/bin/env python3
"""Offline checker for app/index.html. UNTESTED until run.

Stdlib only, no network. Parses index.html with html.parser and checks:
  - exactly one embedded CSV block (script type=text/csv id=checklist-csv)
  - exactly 15 ids R-01..R-15, in order
  - embedded text and parsed rows equal ../data/herdr_5799_repro_checklist.csv
  - no script/link/img/iframe attribute pointing at http, https or //
  - no script has a src attribute
  - inline JS has no network API (fetch, XMLHttpRequest, WebSocket, ...)

Usage:
    python3 app_check.py                 check committed index.html vs CSV
    python3 app_check.py --sync          copy the CSV into the embedded block
    python3 app_check.py --demo          check the checker on synthetic data
    python3 app_check.py --html P --csv Q

Exit 0 pass, 1 a check failed, 2 unreadable file / bad input.
"""
import csv
import io
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_HTML = HERE / "index.html"
DEFAULT_CSV = HERE.parent / "data" / "herdr_5799_repro_checklist.csv"
EXPECTED_IDS = ["R-%02d" % i for i in range(1, 16)]
BLOCK_RE = re.compile(
    r'(<script type="text/csv" id="checklist-csv">)(.*?)(</script>)', re.S)
NET_TOKENS = ("fetch(", "XMLHttpRequest", "WebSocket", "sendBeacon",
              "importScripts", "EventSource", "http:", "https:")
URL_ATTRS = {"script": ("src",), "link": ("href",), "img": ("src",),
             "iframe": ("src",)}


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.scripts = []   # dicts: attrs, data
        self.bad_urls = []
        self._cur = None

    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        for name in URL_ATTRS.get(tag, ()):
            v = a.get(name, "").strip().lower()
            if v.startswith(("http:", "https:", "//")):
                self.bad_urls.append("<%s %s=%s>" % (tag, name, a.get(name)))
        if tag == "script":
            self._cur = {"attrs": a, "data": ""}
            self.scripts.append(self._cur)

    def handle_endtag(self, tag):
        if tag == "script":
            self._cur = None

    def handle_data(self, data):
        if self._cur is not None:
            self._cur["data"] += data


def norm(text):
    return text.replace("\r\n", "\n").replace("\r", "\n")


def parse_rows(text):
    return [r for r in csv.reader(io.StringIO(norm(text).strip("\n"), newline=""))
            if r]


def check(html_text, csv_text):
    """Return a list of problem strings; empty list means all checks pass."""
    problems = []
    page = Page()
    page.feed(html_text)
    page.close()
    blocks = [s for s in page.scripts
              if s["attrs"].get("type") == "text/csv"
              and s["attrs"].get("id") == "checklist-csv"]
    if len(blocks) != 1:
        problems.append("expected 1 embedded csv block, found %d" % len(blocks))
        embedded = ""
    else:
        embedded = blocks[0]["data"]
    if not embedded.strip():
        problems.append("embedded csv block is empty: run app_check.py --sync")
    rows = parse_rows(embedded)
    head = rows[0] if rows else []
    ids = []
    if "repro_id" in head:
        k = head.index("repro_id")
        ids = [r[k].strip() for r in rows[1:] if len(r) > k]
    elif rows:
        problems.append("embedded csv has no repro_id column")
    if ids != EXPECTED_IDS:
        problems.append("ids are not R-01..R-15 in order (found %d: %s)"
                        % (len(ids), ",".join(ids[:20])))
    if norm(embedded).strip("\n") != norm(csv_text).strip("\n"):
        problems.append("embedded csv text differs from the committed csv")
    if rows != parse_rows(csv_text):
        problems.append("embedded csv rows differ from the committed csv rows")
    for s in page.scripts:
        if "src" in s["attrs"]:
            problems.append("script has a src attribute: %s" % s["attrs"]["src"])
        if s["attrs"].get("type") != "text/csv":
            for tok in NET_TOKENS:
                if tok in s["data"]:
                    problems.append("inline js contains network token: " + tok)
    for u in page.bad_urls:
        problems.append("external url attribute: " + u)
    return problems


def sync_text(html_text, csv_text):
    body = norm(csv_text).strip("\n")
    if "</script" in body.lower():
        raise ValueError("csv contains a script end tag; refusing to embed")
    if not BLOCK_RE.search(html_text):
        raise ValueError("embedded csv block not found in html")
    new = BLOCK_RE.sub(lambda m: m.group(1) + "\n" + body + "\n" + m.group(3),
                       html_text, count=1)
    return new


def demo():
    html = DEFAULT_HTML.read_text(encoding="utf-8")
    lines = ["issue_number,repro_id,category,checklist_item,status"]
    for i in range(1, 16):
        lines.append('5799,R-%02d,Cat,"item %d, with comma",missing' % (i, i))
    good_csv = "\n".join(lines) + "\n"
    good = sync_text(html, good_csv)
    fails = 0

    def expect(name, cond):
        nonlocal fails
        print(("PASS " if cond else "FAIL ") + name)
        if not cond:
            fails += 1

    expect("synced page passes", check(good, good_csv) == [])
    expect("empty block flagged", len(check(html, good_csv)) > 0)
    short = "\n".join(lines[:-1]) + "\n"
    expect("dropped row flagged", len(check(sync_text(html, short), short)) > 0)
    expect("csv mismatch flagged",
           len(check(good, good_csv.replace("item 3,", "item three,"))) > 0)
    bad = good.replace("</body>",
                       '<script src="https://example.invalid/x.js"></script></body>')
    expect("http script tag flagged", len(check(bad, good_csv)) > 0)
    bad2 = good.replace("(function () {", "(function () { fetch('x');", 1)
    expect("network call flagged", len(check(bad2, good_csv)) > 0)
    print("--- %d failure(s) ---" % fails)
    return 1 if fails else 0


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    html_p, csv_p, do_sync = DEFAULT_HTML, DEFAULT_CSV, False
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--sync":
            do_sync = True
            i += 1
        elif a == "--demo":
            return demo()
        elif a in ("--html", "--csv") and i + 1 < len(args):
            if a == "--html":
                html_p = Path(args[i + 1])
            else:
                csv_p = Path(args[i + 1])
            i += 2
        elif a in ("-h", "--help"):
            sys.stdout.write(__doc__)
            return 0
        else:
            sys.stderr.write("app_check: bad argument: %s\n" % a)
            return 2
    try:
        html_text = html_p.read_text(encoding="utf-8")
        csv_text = csv_p.read_text(encoding="utf-8")
        if do_sync:
            html_p.write_text(sync_text(html_text, csv_text),
                              encoding="utf-8", newline="")
            html_text = html_p.read_text(encoding="utf-8")
            print("synced csv into %s" % html_p)
    except (OSError, ValueError) as exc:
        sys.stderr.write("app_check: %s\n" % exc)
        return 2
    problems = check(html_text, csv_text)
    for p in problems:
        print("FAIL " + p)
    if not problems:
        print("PASS 15 ids, csv match, no external scripts or network calls")
    print("NOTE browser rendering untested; nothing published")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
