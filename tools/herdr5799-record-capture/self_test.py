#!/usr/bin/env python3
"""Fixture-only offline self-test for record_capture.py. No network, no real folder."""
import hashlib
import io
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import record_capture as rc  # noqa: E402

FAIL = []


def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        FAIL.append(name)


def make(root, name, body):
    d = Path(root) / name
    d.mkdir()
    (d / "self_test.py").write_text(body)
    (d / "data.csv").write_text("a,b\n1,2\n")
    return d


def quiet(fn, argv):
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = fn(argv)
    return code, buf.getvalue()


def main():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        good_out = "PASS a\nPASS b\n--- 0 failure(s) ---\n"
        good = make(root, "good", "print(%r, end='')\n" % good_out)
        rec = rc.capture(good)
        check("pass verdict", rec["verdict"] == "PASSED" and rec["exit_code"] == 0)
        check("stdout verbatim", rec["stdout"] == good_out)
        check("stdout hash", rec["stdout_sha256"] == hashlib.sha256(good_out.encode()).hexdigest())
        md = rc.render_md(rec)
        check("md verdict/command/stdout", "verdict: PASSED" in md and "python3 self_test.py" in md and good_out.rstrip("\n") in md)
        check("folder unchanged no pycache", not rec["folder_changed"] and not (good / "__pycache__").exists())
        bad = make(root, "bad", "import sys\nprint('FAIL x')\nsys.stderr.write('boom\\n')\nsys.exit(3)\n")
        rec = rc.capture(bad)
        check("fail verdict/code/stderr", rec["verdict"] == "FAILED" and rec["exit_code"] == 3 and rec["stderr"] == "boom\n" and rec["stdout"] == "FAIL x\n")
        mut = make(root, "mut", "open('marker.txt','w').write('x')\nprint('PASS')\n")
        rec = rc.capture(mut)
        check("mutation NOT CLEAN", rec["verdict"] == "NOT CLEAN" and rec["changed_files"] == ["marker.txt"])
        til = make(root, "til", "print('~~~')\nprint('x')\nprint('~~~')\n")
        rec = rc.capture(til)
        check("fence longer than tildes", rc.fence(rec["stdout"]) == "~" * 4)
        slow = make(root, "slow", "import time\nprint('start', flush=True)\ntime.sleep(5)\n")
        rec = rc.capture(slow, timeout=1)
        check("timeout verdict", rec["verdict"] == "TIMED OUT" and rec["exit_code"] is None)
        check("defaults", rc.SOURCE_REL == "tools/herdr-5799-repro-checklist" and rc.DEFAULT_OUT_REL == "records/herdr5799-selftest.md")
        check("exact command", rc.EXACT_COMMAND == "python3 tools/herdr5799-record-capture/record_capture.py --execute --out records/herdr5799-selftest.md")
        repo = root / "repo"
        repo.mkdir()
        before = rc.fingerprint(good)
        pend = root / "records" / "herdr5799-selftest.md"
        code, _ = quiet(rc.main, ["--repo-root", str(repo), "--source", str(good), "--out", str(pend)])
        ptxt = pend.read_text(encoding="utf-8") if pend.is_file() else ""
        check("pending exit0 not-run", code == 0 and "NOT RUN" in ptxt and "untested: true" in ptxt and "verdict: PASSED" not in ptxt)
        check("pending exact command", rc.EXACT_COMMAND in ptxt)
        check("pending source unchanged no artifacts", rc.fingerprint(good) == before and not (repo / "ARTIFACTS.md").exists())
        code, _ = quiet(rc.main, ["--repo-root", str(repo), "--source", str(good), "--out", str(good / "r.md")])
        check("out inside source refused exit2", code == 2 and not (good / "r.md").exists() and not (repo / "ARTIFACTS.md").exists())
        code, _ = quiet(rc.main, ["--repo-root", str(repo), "--source", str(good), "--out", str(root / "z.md"), "--artifacts-out", str(good / "ARTIFACTS.md"), "--execute"])
        check("artifacts inside source refused exit2", code == 2 and not (good / "ARTIFACTS.md").exists() and not (root / "z.md").exists())
        empty = root / "empty"; empty.mkdir()
        code, _ = quiet(rc.main, ["--repo-root", str(repo), "--source", str(empty), "--out", str(root / "z2.md")])
        check("missing self_test refused exit2", code == 2 and not (root / "z2.md").exists())
        exec_out = root / "records2" / "exec.md"
        code, text = quiet(rc.main, ["--repo-root", str(repo), "--source", str(good), "--out", str(exec_out), "--execute"])
        etxt = exec_out.read_text(encoding="utf-8") if exec_out.is_file() else ""
        art = repo / "ARTIFACTS.md"
        atxt = art.read_text(encoding="utf-8") if art.is_file() else ""
        h = hashlib.sha256(good_out.encode()).hexdigest()
        check("execute pass exit0 verbatim", code == 0 and good_out.rstrip("\n") in etxt and "exit_code: 0" in etxt and "folder_changed_by_run: False" in etxt)
        check("execute source unchanged", rc.fingerprint(good) == before)
        check("artifacts one passed entry", atxt.count(rc.HEADING) == 1 and rc.EXACT_COMMAND in atxt and "verdict: PASSED" in atxt and h in atxt)
        code, text = quiet(rc.main, ["--repo-root", str(repo), "--source", str(good), "--out", str(exec_out), "--execute", "--json-summary"])
        check("json summary fields", code == 0 and "JSON_SUMMARY " in text and '"verdict": "PASSED"' in text and '"exit_code": 0' in text and '"folder_changed_by_run": false' in text and ('"stdout_sha256": "%s"' % h) in text)
        code, text = quiet(rc.main, ["--repo-root", str(repo), "--source", str(good), "--out", str(exec_out), "--execute"])
        atxt2 = art.read_text(encoding="utf-8") if art.is_file() else ""
        check("second pass deduplicated", code == 0 and "deduplicated" in text and atxt2 == atxt and atxt2.count(rc.HEADING) == 1)
        bad_out = root / "records3" / "bad.md"
        code, _ = quiet(rc.main, ["--repo-root", str(repo), "--source", str(bad), "--out", str(bad_out), "--execute"])
        btxt = bad_out.read_text(encoding="utf-8") if bad_out.is_file() else ""
        atxt3 = art.read_text(encoding="utf-8") if art.is_file() else ""
        check("fail exit1 record written artifacts unchanged", code == 1 and "verdict: FAILED" in btxt and "boom" in btxt and atxt3 == atxt)
        repo2 = root / "repo2"; repo2.mkdir()
        code, _ = quiet(rc.main, ["--repo-root", str(repo2), "--source", str(bad), "--out", str(root / "bad2.md"), "--execute"])
        check("fail creates no artifacts", code == 1 and not (repo2 / "ARTIFACTS.md").exists())
        code, _ = quiet(rc.main, ["--repo-root", str(repo2), "--source", str(mut), "--out", str(root / "mut.md"), "--execute"])
        check("not-clean exit1 no artifacts", code == 1 and not (repo2 / "ARTIFACTS.md").exists())
    print("NOTE throwaway fixtures only; no network, fetch, upload or publish claimed")
    print("NOTE real herdr-5799-repro-checklist folder was not run or confirmed here")
    print("--- %d failure(s) ---" % len(FAIL))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
