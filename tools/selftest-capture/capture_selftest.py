#!/usr/bin/env python3
"""Run a folder's self_test.py alone and record its output verbatim. Stdlib only.

Runs `python3 self_test.py` (no arguments) with the folder as the working
directory, captures stdout, stderr and the exit code exactly, and writes a
Markdown record to --out (which must be outside the folder). It never edits
the folder, its generator, its tests or its data. It hashes every file in the
folder before and after the run and reports NOT CLEAN if the self-test
changed anything (__pycache__ is ignored).

Verdicts: PASSED (exit 0, folder unchanged), FAILED (non-zero exit),
TIMED OUT, NOT CLEAN (the self-test modified its own folder).

Usage:
  python3 capture_selftest.py --folder DIR --out record.md [--json-out r.json] [--timeout 300]
Exit: 0 PASSED, 1 any other verdict (the record is still written), 2 refusal.
It cannot block network access; that is up to the self-test being run.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path


def fingerprint(folder):
    out = {}
    for p in sorted(Path(folder).rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts:
            out[p.relative_to(folder).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def _decode(b):
    if b is None:
        return "", False
    if isinstance(b, str):
        return b, False
    try:
        return b.decode("utf-8"), False
    except UnicodeDecodeError:
        return b.decode("utf-8", errors="replace"), True


def _now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def capture(folder, timeout=300):
    folder = Path(folder)
    if not (folder / "self_test.py").is_file():
        raise ValueError("no self_test.py in %s" % folder)
    before = fingerprint(folder)
    started = _now()
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    timed_out = False
    try:
        r = subprocess.run([sys.executable, "self_test.py"], cwd=str(folder),
                           capture_output=True, timeout=timeout, env=env)
        out_b, err_b, code = r.stdout, r.stderr, r.returncode
    except subprocess.TimeoutExpired as exc:
        timed_out = True
        out_b, err_b, code = exc.stdout, exc.stderr, None
    finished = _now()
    after = fingerprint(folder)
    stdout, lossy_o = _decode(out_b)
    stderr, lossy_e = _decode(err_b)
    changed = before != after
    if timed_out:
        verdict = "TIMED OUT"
    elif changed:
        verdict = "NOT CLEAN"
    elif code == 0:
        verdict = "PASSED"
    else:
        verdict = "FAILED"
    return {
        "folder": str(folder),
        "command": "cd %s && python3 self_test.py" % folder,
        "started": started, "finished": finished,
        "python": sys.version.split()[0],
        "exit_code": code, "timed_out": timed_out,
        "folder_changed": changed,
        "changed_files": sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k)),
        "stdout": stdout, "stderr": stderr,
        "stdout_sha256": hashlib.sha256(stdout.encode("utf-8")).hexdigest(),
        "lossy_decode": lossy_o or lossy_e,
        "verdict": verdict,
    }


def fence(text):
    runs = re.findall("~+", text)
    n = max([len(m) for m in runs] + [2]) + 1
    return "~" * n


def render_md(rec):
    f = fence(rec["stdout"] + rec["stderr"])
    lines = ["# Self-test record", "",
             "verdict: %s" % rec["verdict"],
             "command: %s" % rec["command"],
             "exit_code: %s" % rec["exit_code"],
             "started: %s" % rec["started"],
             "finished: %s" % rec["finished"],
             "python: %s" % rec["python"],
             "folder_changed_by_run: %s" % rec["folder_changed"],
             "stdout_sha256: %s" % rec["stdout_sha256"]]
    if rec["changed_files"]:
        lines.append("changed_files: %s" % ", ".join(rec["changed_files"]))
    if rec["lossy_decode"]:
        lines.append("note: output was not valid UTF-8; some bytes are shown as replacement characters")
    lines += ["", "## stdout (verbatim)", "", f, rec["stdout"].rstrip("\n"), f, "",
              "## stderr (verbatim)", "", f, rec["stderr"].rstrip("\n"), f, ""]
    return "\n".join(lines)


def _inside(path, folder):
    p = Path(path).resolve()
    r = Path(folder).resolve()
    return p == r or r in p.parents


def main(argv=None):
    ap = argparse.ArgumentParser(description="Run a folder's self_test.py and record its output verbatim.")
    ap.add_argument("--folder", required=True)
    ap.add_argument("--out", required=True, help="Markdown record path, outside --folder")
    ap.add_argument("--json-out", default=None)
    ap.add_argument("--timeout", type=float, default=300)
    a = ap.parse_args(argv)
    if not Path(a.folder).is_dir() or not (Path(a.folder) / "self_test.py").is_file():
        print("REFUSED: %s has no self_test.py" % a.folder)
        return 2
    for p in [a.out] + ([a.json_out] if a.json_out else []):
        if _inside(p, a.folder):
            print("REFUSED: output path must be outside the tested folder: %s" % p)
            return 2
    rec = capture(a.folder, a.timeout)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_md(rec), encoding="utf-8")
    if a.json_out:
        jp = Path(a.json_out)
        jp.parent.mkdir(parents=True, exist_ok=True)
        jp.write_text(json.dumps(rec, indent=2) + "\n", encoding="utf-8")
    print("verdict=%s exit_code=%s record=%s" % (rec["verdict"], rec["exit_code"], out.resolve()))
    return 0 if rec["verdict"] == "PASSED" else 1


if __name__ == "__main__":
    sys.exit(main())
