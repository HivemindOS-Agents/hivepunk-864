#!/usr/bin/env python3
"""Offline self-test for herdr-5799-repro-checklist.

Runs this folder's own generator code and CLI on synthetic temp files
and compares what comes out with what should. No network, no files
outside this folder. Exits 0 only when every check passes.
Also verifies app/index.html and app/app.json exist, that the page
loads/renders the committed CSV, that the committed CSV still
byte-matches the generator, and that README.md carries valid Hugging
Face dataset card front matter whose data_files path exists.
"""
import csv
import io
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
import make_dataset as md  # noqa: E402

SCRIPT = os.path.join(ROOT, "make_dataset.py")

EXPECTED_HEADER = [
    "issue_number", "title", "state", "url", "repo_owner_note", "author",
    "labels", "comments", "comments_verified", "created_at", "updated_at",
    "source", "verified_on", "repro_id", "category", "checklist_item",
    "status",
]
EXPECTED_IDS = ["R-%02d" % i for i in range(1, 16)]
EXPECTED_CATEGORIES = (["Environment"] * 4 + ["Work in progress"] * 3 +
                       ["Evidence"] * 3 + ["Reproduction attempt"] * 4 +
                       ["Close-out"])
EXPECTED_ISSUE = {
    "issue_number": "5799",
    "title": "Copilot sidebar shows idle during work",
    "state": "open",
    "url": "https://github.com/herdrdev/herdr/issues/5799",
    "author": "KevInTheCloud5617",
    "labels": "agent-detection; bug; p2; triaged; windows",
    "comments": "1",
    "created_at": "2026-11-04",
    "source": "https://github.com/herdrdev/herdr/issues/5799",
    "verified_on": "2026-12-04",
}
ISSUE_COLS = EXPECTED_HEADER[:13]
DATA_FILES = "data/herdr_5799_repro_checklist.csv"


def parse_front_matter(text):
    """Minimal stdlib parser for the YAML subset used in the dataset card.

    Supports top-level 'key: value', 'key:' followed by '- item' lines,
    and list items that are 'k: v' mappings with indented 'k: v'
    continuation lines. Raises ValueError on anything else.
    """
    text = text.replace("\r\n", "\n")
    if not text.startswith("---\n"):
        raise ValueError("front matter must start with ---")
    end = text.find("\n---\n", 3)
    if end == -1:
        if text.endswith("\n---"):
            end = len(text) - 4
        else:
            raise ValueError("front matter has no closing ---")
    block = text[4:end]
    data = {}
    current = None
    for raw in block.split("\n"):
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        if raw.startswith("- "):
            if current is None or not isinstance(data.get(current), list):
                raise ValueError("list item without a list key: %r" % raw)
            item = raw[2:].strip()
            if ": " in item or item.endswith(":"):
                k, _, v = item.partition(":")
                data[current].append({k.strip(): v.strip()})
            else:
                data[current].append(item)
        elif raw.startswith(" "):
            if (current is None or not isinstance(data.get(current), list)
                    or not data[current]
                    or not isinstance(data[current][-1], dict)):
                raise ValueError("unexpected indented line: %r" % raw)
            k, sep, v = raw.strip().partition(":")
            if not sep:
                raise ValueError("bad mapping line: %r" % raw)
            data[current][-1][k.strip()] = v.strip()
        else:
            k, sep, v = raw.partition(":")
            if not sep or not k.strip():
                raise ValueError("bad line: %r" % raw)
            v = v.strip()
            current = k.strip()
            data[current] = v if v else []
    return data


def untested_section(text):
    marker = "## Untested"
    i = text.find(marker)
    if i == -1:
        return ""
    rest = text[i + len(marker):]
    j = rest.find("\n## ")
    return rest if j == -1 else rest[:j]


def main():
    failures = []

    def check(name, ok):
        print(("PASS " if ok else "FAIL ") + name)
        if not ok:
            failures.append(name)

    rows = md.rows()
    check("generator FIELDNAMES", md.FIELDNAMES == EXPECTED_HEADER)
    check("generator has 15 rows", len(rows) == 15)
    check("repro ids R-01..R-15 in order",
          [r["repro_id"] for r in rows] == EXPECTED_IDS)
    check("categories", [r["category"] for r in rows] == EXPECTED_CATEGORIES)
    check("all status missing", all(r["status"] == "missing" for r in rows))

    for key in sorted(EXPECTED_ISSUE):
        value = EXPECTED_ISSUE[key]
        check("issue field %s = %r" % (key, value),
              all(r[key] == value for r in rows))
    check("updated_at unverified (UNKNOWN)",
          all(r["updated_at"] == "UNKNOWN" for r in rows))
    check("repo owner marked UNKNOWN",
          all(r["repo_owner_note"].startswith("UNKNOWN") for r in rows))
    check("repo owner note names both candidate owners",
          all("herdrdev/herdr" in r["repo_owner_note"] and
              "ogulcancelik/herdr" in r["repo_owner_note"] for r in rows))
    check("comment count flagged for recheck",
          all("one snippet" in r["comments_verified"] for r in rows))
    check("issue fields identical on every row",
          all(tuple(r[k] for k in ISSUE_COLS) ==
              tuple(rows[0][k] for k in ISSUE_COLS) for r in rows))

    text = md.render_csv()
    check("rendered header", text.splitlines()[0] == ",".join(EXPECTED_HEADER))
    parsed = list(csv.DictReader(io.StringIO(text)))
    check("rendered rows match rows()", parsed == rows)
    check("round-trip ids", [r["repro_id"] for r in parsed] == EXPECTED_IDS)
    check("rendered rows carry verified issue fields",
          all(all(r[k] == v for k, v in EXPECTED_ISSUE.items()) for r in parsed))

    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "sub", "herdr_5799_repro_checklist.csv")
        proc = subprocess.run([sys.executable, SCRIPT, out],
                              capture_output=True, text=True)
        check("CLI exits 0", proc.returncode == 0)
        check("CLI stdout matches render", proc.stdout == text)
        check("CLI file exists and matches render",
              os.path.exists(out) and
              open(out, encoding="utf-8").read() == text)
        if os.path.exists(out):
            with open(out, encoding="utf-8", newline="") as fh:
                temp_rows = list(csv.DictReader(fh))
            check("temp CSV has 15 rows", len(temp_rows) == 15)
            check("temp CSV ids in order",
                  [r["repro_id"] for r in temp_rows] == EXPECTED_IDS)
            check("temp CSV carries verified issue fields",
                  all(all(r[k] == v for k, v in EXPECTED_ISSUE.items())
                      for r in temp_rows))
            check("temp CSV updated_at UNKNOWN",
                  all(r["updated_at"] == "UNKNOWN" for r in temp_rows))

    csv_path = os.path.join(ROOT, "data", "herdr_5799_repro_checklist.csv")
    check("committed data CSV exists", os.path.exists(csv_path))
    if os.path.exists(csv_path):
        committed = open(csv_path, encoding="utf-8").read()
        check("committed data CSV matches generator output", committed == text)
        check("committed data CSV still byte-matches generator (app step)", committed == md.render_csv())
        check("committed data CSV header",
              committed.splitlines()[0] == ",".join(EXPECTED_HEADER))
        committed_rows = list(csv.DictReader(io.StringIO(committed)))
        check("committed data CSV has 15 rows", len(committed_rows) == 15)
        check("committed data CSV ids in order",
              [r["repro_id"] for r in committed_rows] == EXPECTED_IDS)
        check("committed data CSV carries verified issue fields",
              all(all(r[k] == v for k, v in EXPECTED_ISSUE.items())
                  for r in committed_rows))
        check("app CSV rows equal generator rows", committed_rows == rows)
        with open(csv_path, "rb") as fh:
            raw_bytes = fh.read()
        check("committed CSV raw bytes equal generator bytes (card step)",
              raw_bytes == md.render_csv().encode("utf-8"))

    app_index = os.path.join(ROOT, "app", "index.html")
    app_json = os.path.join(ROOT, "app", "app.json")
    check("app/index.html exists", os.path.isfile(app_index))
    check("app/app.json exists", os.path.isfile(app_json))
    if os.path.isfile(app_index):
        html = open(app_index, encoding="utf-8").read()
        check("app index non-empty", len(html) > 500)
        check("app index references committed CSV path",
              "data/herdr_5799_repro_checklist.csv" in html)
        check("app index loads CSV via fetch", "fetch(" in html)
        check("app index renders repro_id", "repro_id" in html)
        check("app index renders checklist_item", "checklist_item" in html)
        check("app index renders category and status",
              "category" in html and "status" in html)
        check("app index mentions issue 5799", "5799" in html)
        check("app index has disclosure", "HivemindOS agent #864" in html)
        check("app index parses CSV (parser present)",
              "parseCsv" in html or "split" in html)
        check("app index builds table rows", "createElement" in html or "innerHTML" in html or "tbody" in html)
    if os.path.isfile(app_json):
        try:
            meta = json.loads(open(app_json, encoding="utf-8").read())
            check("app/app.json parses as JSON", True)
            check("app.json tool matches folder", meta.get("tool") == "herdr-5799-repro-checklist")
            check("app.json slug matches folder", meta.get("slug") == "herdr-5799-repro-checklist")
            check("app.json title mentions 5799", "5799" in str(meta.get("title", "")))
            check("app.json need_url is issue url",
                  meta.get("need_url") == "https://github.com/herdrdev/herdr/issues/5799")
        except Exception as exc:
            check("app/app.json parses as JSON (%s)" % exc, False)

    # --- front matter parser, on synthetic cards ---
    good = ("---\nlicense: mit\nlanguage:\n- en\nsize_categories:\n- n<1K\n"
            "configs:\n- config_name: default\n  data_files: a/b.csv\n---\n# T\n")
    try:
        g = parse_front_matter(good)
        check("parser: good synthetic card parses", True)
        check("parser: scalar value", g.get("license") == "mit")
        check("parser: list value", g.get("language") == ["en"])
        check("parser: mapping list item",
              g.get("configs") == [{"config_name": "default",
                                    "data_files": "a/b.csv"}])
    except ValueError as exc:
        check("parser: good synthetic card parses (%s)" % exc, False)
    for label, bad in (("no opening", "license: mit\n---\n"),
                       ("no closing", "---\nlicense: mit\n# T\n"),
                       ("orphan list item", "---\n- en\n---\n"),
                       ("no colon", "---\njunk\n---\n")):
        try:
            parse_front_matter(bad)
            check("parser rejects bad card: %s" % label, False)
        except ValueError:
            check("parser rejects bad card: %s" % label, True)

    # --- README dataset card ---
    readme_path = os.path.join(ROOT, "README.md")
    check("README.md exists", os.path.isfile(readme_path))
    if os.path.isfile(readme_path):
        readme = open(readme_path, encoding="utf-8").read()
        check("README starts with front matter delimiter",
              readme.startswith("---\n"))
        try:
            fm = parse_front_matter(readme)
            check("README front matter parses", True)
        except ValueError as exc:
            fm = {}
            check("README front matter parses (%s)" % exc, False)
        check("front matter license present", bool(fm.get("license")))
        check("front matter license is mit", fm.get("license") == "mit")
        check("front matter language is [en]", fm.get("language") == ["en"])
        check("front matter size_categories is [n<1K]",
              fm.get("size_categories") == ["n<1K"])
        configs = fm.get("configs")
        ok_cfg = (isinstance(configs, list) and len(configs) >= 1 and
                  all(isinstance(c, dict) for c in configs))
        check("front matter configs is a list of mappings", ok_cfg)
        data_files = configs[0].get("data_files") if ok_cfg else None
        check("configs data_files is the CSV path", data_files == DATA_FILES)
        if isinstance(data_files, str):
            check("data_files path is relative and stays in folder",
                  not os.path.isabs(data_files) and
                  ".." not in data_files.split("/"))
            target = os.path.join(ROOT, *data_files.split("/"))
            check("data_files path exists in the folder",
                  os.path.isfile(target))
        else:
            check("data_files path exists in the folder", False)
        check("CSV row count within size_categories n<1K",
              os.path.exists(csv_path) and
              len(list(csv.DictReader(open(csv_path, encoding="utf-8")))) < 1000)
        sec = untested_section(readme)
        check("README has Untested section", bool(sec.strip()))
        check("Untested section cites run 47322173929", "47322173929" in sec)
        check("README keeps publish-as-is note",
              "hivepunk-864-6951a40d/herdr-5799-repro-checklist" in readme)
        check("README has no triple-backtick fences",
              ("`" * 3) not in readme)

    print("--- %d failure(s) ---" % len(failures))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
