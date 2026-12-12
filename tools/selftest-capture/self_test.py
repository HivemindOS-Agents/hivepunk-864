#!/usr/bin/env python3
"""Offline self-test for capture_selftest.py and run_herdr5799.py. Throwaway fixtures only."""
import hashlib
import io
import json
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import capture_selftest as cs  # noqa: E402
import run_herdr5799 as rh  # noqa: E402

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
        rec = cs.capture(good)
        check("pass verdict", rec["verdict"] == "PASSED" and rec["exit_code"] == 0)
        check("stdout verbatim", rec["stdout"] == good_out)
        check("stdout hash", rec["stdout_sha256"] == hashlib.sha256(good_out.encode()).hexdigest())
        md = cs.render_md(rec)
        check("md has command and stdout", "python3 self_test.py" in md and "verdict: PASSED" in md and good_out.rstrip("\n") in md)
        check("no pycache and folder unchanged", not (good / "__pycache__").exists() and rec["folder_changed"] is False)

        bad = make(root, "bad", "import sys\nprint('FAIL x')\nsys.stderr.write('boom\\n')\nsys.exit(3)\n")
        rec = cs.capture(bad)
        check("fail verdict and exit code", rec["verdict"] == "FAILED" and rec["exit_code"] == 3)
        check("stderr captured", rec["stderr"] == "boom\n" and rec["stdout"] == "FAIL x\n")

        mut = make(root, "mut", "open('marker.txt','w').write('x')\nprint('PASS')\n")
        rec = cs.capture(mut)
        check("folder change is NOT CLEAN", rec["verdict"] == "NOT CLEAN" and rec["changed_files"] == ["marker.txt"] and rec["exit_code"] == 0)

        til = make(root, "til", "print('~~~')\nprint('x')\nprint('~~~')\n")
        rec = cs.capture(til)
        md = cs.render_md(rec)
        check("fence longer than tildes in output", cs.fence(rec["stdout"]) == "~~~~" and "~~~~\n~~~\nx\n~~~\n~~~~" in md)

        slow = make(root, "slow", "import time\nprint('start', flush=True)\ntime.sleep(5)\n")
        rec = cs.capture(slow, timeout=1)
        check("timeout verdict", rec["verdict"] == "TIMED OUT" and rec["exit_code"] is None)

        before = cs.fingerprint(good)
        out = root / "rec" / "r.md"
        js = root / "rec" / "r.json"
        code, text = quiet(cs.main, ["--folder", str(good), "--out", str(out), "--json-out", str(js)])
        check("cli pass exit0 and record written", code == 0 and out.is_file() and "verdict=PASSED" in text)
        check("cli record matches capture", good_out.rstrip("\n") in out.read_text(encoding="utf-8"))
        saved = json.loads(js.read_text(encoding="utf-8")) if js.is_file() else {}
        check("cli json record", saved.get("verdict") == "PASSED" and saved.get("stdout") == good_out and saved.get("exit_code") == 0)
        check("tested folder byte-identical after cli", cs.fingerprint(good) == before)

        code2, _ = quiet(cs.main, ["--folder", str(good), "--out", str(good / "r.md")])
        check("out inside folder refused exit2", code2 == 2 and not (good / "r.md").exists())

        empty = root / "empty"
        empty.mkdir()
        code3, text3 = quiet(cs.main, ["--folder", str(empty), "--out", str(root / "x.md")])
        check("folder without self_test.py refused exit2", code3 == 2 and "REFUSED" in text3 and not (root / "x.md").exists())

        code4, _ = quiet(cs.main, ["--folder", str(root / "missing"), "--out", str(root / "y.md")])
        check("missing folder refused exit2", code4 == 2)

        bad_out = root / "rec" / "bad.md"
        code5, _ = quiet(cs.main, ["--folder", str(bad), "--out", str(bad_out)])
        check("cli fail exit1 with record written", code5 == 1 and bad_out.is_file() and "verdict: FAILED" in bad_out.read_text(encoding="utf-8"))

        # --- run_herdr5799 wrapper (fixture source only; real folder untouched) ---
        check("wrapper default source_rel", rh.SOURCE_REL == "tools/herdr-5799-repro-checklist")
        check("wrapper exact command", rh.EXACT_COMMAND == "python3 tools/selftest-capture/run_herdr5799.py --execute --out records/herdr5799-selftest.md")
        check("wrapper prepare command", rh.PREPARE_COMMAND == "python3 tools/selftest-capture/capture_selftest.py --folder tools/herdr-5799-repro-checklist --out records/herdr5799-selftest.md")
        src_before = cs.fingerprint(good)
        art_root = root / "repo"
        art_root.mkdir()
        pend = root / "records" / "herdr5799-selftest.md"
        code6, text6 = quiet(rh.main, ["--repo-root", str(art_root), "--source", str(good), "--out", str(pend)])
        ptxt = pend.read_text(encoding="utf-8") if pend.is_file() else ""
        check("wrapper pending exit0 not-run untested", code6 == 0 and "NOT RUN" in ptxt and "untested: true" in ptxt and "verdict: PASSED" not in ptxt)
        check("wrapper pending has exact command", rh.EXACT_COMMAND in ptxt and rh.PREPARE_COMMAND in ptxt)
        check("wrapper pending left source unchanged", cs.fingerprint(good) == src_before)
        check("wrapper pending wrote no artifacts", not (art_root / "ARTIFACTS.md").exists())
        code7, _ = quiet(rh.main, ["--repo-root", str(art_root), "--source", str(good), "--out", str(good / "rec.md")])
        check("wrapper out inside source refused exit2", code7 == 2 and not (good / "rec.md").exists())
        check("wrapper refusal wrote no artifacts", not (art_root / "ARTIFACTS.md").exists())
        code8, _ = quiet(rh.main, ["--repo-root", str(art_root), "--source", str(empty), "--out", str(root / "z.md")])
        check("wrapper missing self_test refused exit2", code8 == 2 and not (root / "z.md").exists())
        exec_out = root / "records2" / "exec.md"
        code9, text9 = quiet(rh.main, ["--repo-root", str(art_root), "--source", str(good), "--out", str(exec_out), "--execute"])
        etxt = exec_out.read_text(encoding="utf-8") if exec_out.is_file() else ""
        check("wrapper execute pass exit0 verbatim", code9 == 0 and "verdict=PASSED" in text9 and good_out.rstrip("\n") in etxt and "exit_code: 0" in etxt)
        check("wrapper execute source unchanged", cs.fingerprint(good) == src_before)
        art = art_root / "ARTIFACTS.md"
        atxt = art.read_text(encoding="utf-8") if art.is_file() else ""
        check("artifacts created on execute pass", art.is_file() and atxt.startswith("# Artifacts"))
        check("artifacts exact command and result", rh.EXACT_COMMAND in atxt and "verdict: PASSED" in atxt and "exit_code: 0" in atxt)
        check("artifacts source unchanged line", "folder_changed_by_run: False" in atxt and "source_folder_after_run: unchanged" in atxt)
        check("artifacts record path and hash", str(exec_out) in atxt and hashlib.sha256(good_out.encode()).hexdigest() in atxt)
        bad_exec = root / "records3" / "bad.md"
        code10, _ = quiet(rh.main, ["--repo-root", str(art_root), "--source", str(bad), "--out", str(bad_exec), "--execute"])
        btxt = bad_exec.read_text(encoding="utf-8") if bad_exec.is_file() else ""
        check("wrapper execute fail exit1 record written", code10 == 1 and bad_exec.is_file() and "verdict: FAILED" in btxt and "exit_code: 3" in btxt and "boom" in btxt)
        atxt2 = art.read_text(encoding="utf-8") if art.is_file() else ""
        check("artifacts unchanged on fail", atxt2 == atxt and "verdict: FAILED" not in atxt2 and atxt2.count("herdr-5799 self-test capture") == 1)
        art_root2 = root / "repo2"
        art_root2.mkdir()
        bad_exec2 = root / "records4" / "bad2.md"
        code10b, _ = quiet(rh.main, ["--repo-root", str(art_root2), "--source", str(bad), "--out", str(bad_exec2), "--execute"])
        check("artifacts not created on fail with none existing", code10b == 1 and bad_exec2.is_file() and not (art_root2 / "ARTIFACTS.md").exists())
        code11, _ = quiet(rh.main, ["--repo-root", str(art_root), "--source", str(good), "--out", str(root / "w.md"), "--artifacts-out", str(good / "ARTIFACTS.md"), "--execute"])
        check("wrapper artifacts inside source refused exit2", code11 == 2 and not (good / "ARTIFACTS.md").exists())
        atxt3 = art.read_text(encoding="utf-8") if art.is_file() else ""
        check("artifacts unchanged after refusal", atxt3 == atxt)

    print("NOTE throwaway fixture folders only; no network, no upload, no publish claimed")
    print("NOTE the real herdr-5799-repro-checklist folder was not run or confirmed here")
    print("--- %d failure(s) ---" % len(FAIL))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
