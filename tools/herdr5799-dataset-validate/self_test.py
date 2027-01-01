#!/usr/bin/env python3
"""Fixture-only self-test for validate.py. Offline.

Imports the tool (validate.py) and calls its functions. It never starts
validate.py as a program, uses no network and no process call.
"""
import sys
import tempfile
from pathlib import Path

import validate as v

FAIL = []


def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        FAIL.append(name)


def make(root, name, rows, readme="# ds\n"):
    d = Path(root) / name
    (d / "data").mkdir(parents=True)
    (d / "README.md").write_text(readme)
    lines = ["step,claim_label,source_url"] + rows
    (d / "data" / "d.csv").write_text("\n".join(lines) + "\n")
    return d


def good_rows(n=15):
    r = ["s%d,DERIVED,https://example.org/%d" % (i, i) for i in range(n)]
    r.append("issue 5799,FACT,https://example.org/f")
    return r


def main():
    with tempfile.TemporaryDirectory() as t:
        check("valid", v.validate(make(t, "ok", good_rows()))[0] == 0)
        check("14 rows fails", v.validate(make(t, "short", good_rows(14)))[0] == 1)
        check("no fact fails", v.validate(make(t, "nf", good_rows()[:-1] + ["x,DERIVED,https://e.org"]))[0] == 1)
        check("bad label", v.validate(make(t, "bl", good_rows()[:-1] + ["5799,GUESS,https://e.org"]))[0] == 1)
        check("bad url", v.validate(make(t, "bu", good_rows()[:-1] + ["5799,FACT,ftp://e"]))[0] == 1)
        check("empty readme", v.validate(make(t, "er", good_rows(), readme=""))[0] == 1)
        check("missing dir", v.validate(Path(t) / "nope")[0] == 2)
        d = Path(t) / "nc"
        (d / "data").mkdir(parents=True)
        (d / "README.md").write_text("# ds\n")
        check("no csv", v.validate(d)[0] == 1)
        d = make(t, "col", good_rows())
        (d / "data" / "d.csv").write_text("a,b\n1,2\n")
        check("missing column", v.validate(d)[0] == 1)
    print("NOTE fixtures only; real herdr-5799-dataset not checked")
    print("--- %d failure(s) ---" % len(FAIL))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
