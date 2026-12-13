#!/usr/bin/env python3
"""Fixture-only offline self-test for app_check.py. No network."""
import io
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import app_check as ac  # noqa: E402

FAIL = []


def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        FAIL.append(name)


def make_csv(path, n_check, n_fact, kind_head="kind", extra_rows=(), bom=False, blanks=False):
    lines = ["id,%s,text" % kind_head]
    for i in range(n_check):
        lines.append("c%d,checklist,step %d" % (i + 1, i + 1))
    if blanks:
        lines.append(",,")
    for i in range(n_fact):
        lines.append("f%d,fact,issue 5799 fact %d" % (i + 1, i + 1))
    lines.extend(extra_rows)
    data = ("\n".join(lines) + "\n").encode("utf-8")
    if bom:
        data = b"\xef\xbb\xbf" + data
    Path(path).write_bytes(data)
    return Path(path)


def run(argv):
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = ac.main(argv)
    return code, buf.getvalue()


def main():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        good = make_csv(root / "good.csv", 15, 3)
        before = good.read_bytes()
        code, out = run([str(good)])
        check("15 checklist + facts ok exit0", code == 0 and "RESULT: OK" in out)
        check("reports 5799 fact rows", "fact_rows_mentioning_5799=3" in out)
        check("csv bytes unchanged (read-only)", good.read_bytes() == before)
        code, out = run([str(make_csv(root / "c14.csv", 14, 3))])
        check("14 checklist rows mismatch exit1", code == 1 and "expected exactly 15" in out)
        code, out = run([str(make_csv(root / "c16.csv", 16, 3))])
        check("16 checklist rows mismatch exit1", code == 1 and "checklist rows: 16" in out)
        code, out = run([str(make_csv(root / "nofact.csv", 15, 0))])
        check("no fact rows mismatch exit1", code == 1 and "no issue 5799 fact rows" in out)
        code, _ = run([str(good), "--facts", "3"])
        check("exact facts 3 ok", code == 0)
        code, out = run([str(good), "--facts", "2"])
        check("exact facts 2 mismatch", code == 1 and "fact rows: 3, expected exactly 2" in out)
        nokind = root / "nokind.csv"
        nokind.write_text("id,label,text\n1,a,b\n")
        code, out = run([str(nokind)])
        check("missing kind column exit1", code == 1 and "no kind column" in out)
        code, out = run([str(make_csv(root / "other.csv", 15, 2, extra_rows=["x1,banana,huh"]))])
        check("unclassified row exit1", code == 1 and "neither checklist nor fact" in out)
        custom = make_csv(root / "custom.csv", 15, 2, kind_head="Part")
        code, _ = run([str(custom)])
        check("unknown header without --kind-col exit1", code == 1)
        code, out = run([str(custom), "--kind-col", "Part"])
        check("--kind-col Part ok", code == 0 and "kind_col=Part" in out)
        code, _ = run([str(custom), "--kind-col", "Nope"])
        check("bad --kind-col exit2", code == 2)
        code, out = run([str(make_csv(root / "bom.csv", 15, 2, bom=True))])
        check("utf-8 BOM ok exit0", code == 0 and "RESULT: OK" in out)
        code, out = run([str(make_csv(root / "blank.csv", 15, 2, blanks=True))])
        check("blank rows ignored ok exit0", code == 0 and "rows=17" in out)
        code, out = run([str(make_csv(root / "alt.csv", 15, 2, extra_rows=["x1,ISSUE-FACT,5799"]))])
        check("case-insensitive kind value ok", code == 0)
        code, out = run([str(make_csv(root / "val.csv", 15, 2, extra_rows=["x1,weird,5799 note"]))])
        check("unclassified custom value exit1", code == 1)
        code, out = run([str(make_csv(root / "val2.csv", 15, 2, extra_rows=["x1,weird,5799 note"])),
                         "--checklist-value", "checklist", "--fact-value", "weird"])
        check("--checklist-value/--fact-value ok exit0", code == 0 and "RESULT: OK" in out)
        code, _ = run([str(good), "--checklist", "15"])
        check("--checklist 15 ok", code == 0)
        code, _ = run([str(good), "--checklist", "14"])
        check("--checklist 14 mismatch exit1", code == 1)
        d = root / "one"
        d.mkdir()
        make_csv(d / "data.csv", 15, 2)
        code, out = run([str(d)])
        check("directory with one csv ok", code == 0 and "RESULT: OK" in out)
        d2 = root / "two"
        d2.mkdir()
        make_csv(d2 / "a.csv", 15, 2)
        make_csv(d2 / "b.csv", 15, 2)
        code, out = run([str(d2)])
        check("directory with two csvs exit2", code == 2 and "exactly one .csv" in out)
        code, out = run([str(root / "missing.csv")])
        check("missing path exit2", code == 2 and "no such file" in out)
    print("NOTE throwaway fixtures only; no network, fetch, upload or publish claimed")
    print("NOTE no real checklist folder was run or read here")
    print("--- %d failure(s) ---" % len(FAIL))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
