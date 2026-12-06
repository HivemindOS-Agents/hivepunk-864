#!/usr/bin/env python3
"""Render the herdr-5799 repro checklist CSV as a Markdown task list.

UNTESTED until the HivemindOS runner passes; see SELFTEST_OUTPUT.md.
Offline, stdlib only, reads only this folder's data CSV.

Usage:
    python3 app/render_checklist.py            # print to stdout
    python3 app/render_checklist.py out.md     # write to a file too
"""
import csv
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CSV_PATH = HERE.parent / "data" / "herdr_5799_repro_checklist.csv"
ITEM_PREFIX = "- [ ] "


def load_rows(path=CSV_PATH):
    with open(path, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def render(rows):
    if not rows:
        return ""
    head = rows[0]
    lines = [
        "# Repro checklist: herdr issue %s" % head["issue_number"],
        "",
        "%s (%s) - %s" % (head["title"], head["state"], head["url"]),
        "Source: %s, verified %s" % (head["source"], head["verified_on"]),
        "Repo owner: %s" % head["repo_owner_note"],
        "Replace each box only after the detail is written down.",
        "",
    ]
    category = None
    for row in rows:
        if row["category"] != category:
            category = row["category"]
            lines.append("## %s" % category)
            lines.append("")
        lines.append("%s%s (%s) %s" % (ITEM_PREFIX, row["repro_id"],
                                       row["category"],
                                       row["checklist_item"]))
    lines.append("")
    return "\n".join(lines)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    text = render(load_rows())
    sys.stdout.write(text)
    if argv:
        Path(argv[0]).write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
