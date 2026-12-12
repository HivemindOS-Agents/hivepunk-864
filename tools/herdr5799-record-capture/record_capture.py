#!/usr/bin/env python3
"""Capture tools/herdr-5799-repro-checklist/self_test.py output verbatim.

Stdlib only. Runs the source folder's self_test.py alone (no arguments,
cwd=source), writes verbatim stdout/stderr/exit-code to a record outside
the source (default <repo-root>/records/herdr5799-selftest.md), and
appends ONE deduplicated ARTIFACTS.md entry only on PASSED (exit 0 and
folder unchanged). Never edits the source, its generator, its tests, or
the 15 checklist rows; never fetches or publishes.

Default (no --execute): PENDING record only, nothing is run.
--execute: run, write record, append ARTIFACTS entry only if PASSED.
--json-summary: on an executed run, also print one JSON_SUMMARY line and
write the same object as a standalone JSON file beside the record
(default: the record path plus ".json", e.g.
records/herdr5799-selftest.md -> records/herdr5799-selftest.json);
--json-summary-out overrides the path, or "none" prints the line only.
The JSON file is outside the source folder; a path inside/equal to the
source is refused (exit 2) before anything is written.
Refusals (exit 2, nothing written): --out/--artifacts-out inside/equal
to source, --json-summary file inside/equal to source, or source has no
self_test.py.
Exit: 0 PASSED/pending, 1 executed non-PASSED (record still written), 2 refusal.
"""
import argparse
import datetime
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

SOURCE_REL = "tools/herdr-5799-repro-checklist"
DEFAULT_OUT_REL = "records/herdr5799-selftest.md"
ARTIFACTS_REL = "ARTIFACTS.md"
JSON_SUFFIX = ".json"
HEADING = "## herdr-5799 self-test capture"
EXACT_COMMAND = ("python3 tools/herdr5799-record-capture/record_capture.py "
                 "--execute --out records/herdr5799-selftest.md")


def _inside(path, folder):
    p = Path(path).resolve()
    r = Path(folder).resolve()
    return p == r or r in p.parents


def fingerprint(folder):
    # Sha256 plus size/mtime_ns/ctime_ns per file. Hash alone misses a run
    # that rewrites a file with identical bytes (truncate + same content):
    # the write still changes mtime/ctime, so such a run is NOT CLEAN even
    # though the final content hash matches the starting hash. Unchanged
    # files keep identical stat values, so clean runs still compare equal.
    out = {}
    folder = Path(folder)
    for p in sorted(folder.rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts:
            try:
                st = p.stat()
                stamp = "%s:%s:%s" % (st.st_size, st.st_mtime_ns, st.st_ctime_ns)
            except OSError:
                stamp = "stat-failed"
            digest = hashlib.sha256(p.read_bytes()).hexdigest()
            out[p.relative_to(folder).as_posix()] = "%s:%s" % (digest, stamp)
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


def fence(text):
    runs = re.findall("~+", text)
    n = max([len(m) for m in runs] + [2]) + 1
    return "~" * n


def capture(folder, timeout=300):
    folder = Path(folder)
    if not (folder / "self_test.py").is_file():
        raise ValueError("no self_test.py in %s" % folder)
    before = fingerprint(folder)
    started = _now()
    import os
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
        lines.append("note: output was not valid UTF-8; some bytes shown as replacement characters")
    lines += ["", "## stdout (verbatim)", "", f, rec["stdout"].rstrip("\n"), f, "",
              "## stderr (verbatim)", "", f, rec["stderr"].rstrip("\n"), f, ""]
    return "\n".join(lines)


def pending_record(source):
    f = "~" * 3
    lines = ["# Self-test record (PENDING - NOT RUN)", "",
             "verdict: NOT RUN (PENDING OWNER EXECUTION)",
             "source_folder: %s" % source, "untested: true",
             "note: Prepared only; self_test.py was not run to produce this record.",
             "note: No fetch or publish claimed; the 15 checklist rows were not regenerated or edited.",
             "", "## Exact command to run from the repository root", "",
             f, EXACT_COMMAND, f, "",
             "After a passed run, commit this overwritten record and the ARTIFACTS.md entry.", ""]
    return "\n".join(lines)


def artifacts_entry(rec, record_out):
    unchanged = "unchanged" if not rec["folder_changed"] else "CHANGED by run: %s" % (", ".join(rec["changed_files"]) or "(see record)")
    lines = [HEADING, "",
             "- command: `%s`" % EXACT_COMMAND,
             "- record: `%s`" % record_out,
             "- verdict: %s" % rec["verdict"],
             "- exit_code: %s" % rec["exit_code"],
             "- finished: %s" % rec["finished"],
             "- folder_changed_by_run: %s" % rec["folder_changed"],
             "- source_folder_after_run: %s" % unchanged,
             "- stdout_sha256: %s" % rec["stdout_sha256"],
             "- note: verbatim stdout/stderr are in the record; no fetch or publish claimed", ""]
    return "\n".join(lines)


def already_recorded(path, stdout_sha256):
    p = Path(path)
    if not p.is_file():
        return False
    text = p.read_text(encoding="utf-8")
    return HEADING in text and ("stdout_sha256: %s" % stdout_sha256) in text


def append_artifacts(path, text):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    prior = p.read_text(encoding="utf-8") if p.is_file() else ""
    if prior and not prior.endswith("\n"):
        prior += "\n"
    if not prior:
        prior = "# Artifacts\n\n"
    p.write_text(prior + text, encoding="utf-8")


def write_out(out, text):
    p = Path(out)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def summary_obj(rec):
    """The one summary object: printed as JSON_SUMMARY and written as JSON."""
    return {
        "verdict": rec["verdict"],
        "exit_code": rec["exit_code"],
        "folder_changed_by_run": rec["folder_changed"],
        "stdout_sha256": rec["stdout_sha256"],
    }


def summary_line(rec):
    return "JSON_SUMMARY " + json.dumps(summary_obj(rec), sort_keys=True)


def default_json_path(out):
    return str(out) + JSON_SUFFIX


def run(source, out, execute=False, timeout=300, artifacts_out=None,
        json_summary=False, json_summary_out=None):
    src = Path(source)
    if _inside(out, src):
        print("REFUSED: --out must be outside the source folder: %s" % out)
        return 2
    if artifacts_out is not None and _inside(artifacts_out, src):
        print("REFUSED: --artifacts-out must be outside the source folder: %s" % artifacts_out)
        return 2
    json_path = None
    if json_summary and execute:
        json_path = json_summary_out if json_summary_out else default_json_path(out)
        if _inside(json_path, src):
            print("REFUSED: --json-summary file must be outside the source folder: %s" % json_path)
            return 2
    if not (src / "self_test.py").is_file():
        print("REFUSED: %s has no self_test.py" % src)
        return 2
    if not execute:
        write_out(out, pending_record(src))
        print("PENDING written (not run, untested): %s" % Path(out).resolve())
        print("exact command: %s" % EXACT_COMMAND)
        return 0
    rec = capture(src, timeout)
    header = ("# Self-test record (executed via record_capture.py)\n\n"
              "source_folder: %s\nuntested: false for this executed run; "
              "no fetch or publish claimed\n\n" % src)
    write_out(out, header + render_md(rec))
    passed = rec["verdict"] == "PASSED" and rec["exit_code"] == 0 and not rec["folder_changed"]
    appended = False
    deduped = False
    if passed and artifacts_out is not None:
        if already_recorded(artifacts_out, rec["stdout_sha256"]):
            deduped = True
        else:
            append_artifacts(artifacts_out, artifacts_entry(rec, out))
            appended = True
    print("verdict=%s exit_code=%s record=%s" % (rec["verdict"], rec["exit_code"], Path(out).resolve()))
    if appended:
        print("artifacts appended: %s" % Path(artifacts_out).resolve())
    elif deduped:
        print("artifacts already recorded (deduplicated, no new entry): %s" % Path(artifacts_out).resolve())
    if json_summary:
        write_out(json_path, json.dumps(summary_obj(rec), indent=2, sort_keys=True) + "\n")
        print("json_summary_file=%s" % Path(json_path).resolve())
        print(summary_line(rec))
    return 0 if passed else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="Capture herdr-5799 self_test.py output verbatim outside its folder.")
    ap.add_argument("--repo-root", default=".")
    ap.add_argument("--source", default=None, help="default: <repo-root>/" + SOURCE_REL)
    ap.add_argument("--out", default=None, help="default: <repo-root>/" + DEFAULT_OUT_REL)
    ap.add_argument("--artifacts-out", default=None, help="default: <repo-root>/" + ARTIFACTS_REL + "; 'none' disables")
    ap.add_argument("--execute", action="store_true", help="actually run self_test.py; default writes PENDING only")
    ap.add_argument("--json-summary", action="store_true", help="on --execute also print one JSON_SUMMARY line and write the same object as a JSON file beside the record")
    ap.add_argument("--json-summary-out", default=None, help="path of that JSON file (default: <out> + .json); 'none' prints the line only")
    ap.add_argument("--timeout", type=float, default=300)
    a = ap.parse_args(argv)
    root = Path(a.repo_root)
    source = a.source if a.source else str(root / SOURCE_REL)
    out = a.out if a.out else str(root / DEFAULT_OUT_REL)
    if a.artifacts_out is None:
        artifacts_out = str(root / ARTIFACTS_REL)
    elif a.artifacts_out == "none":
        artifacts_out = None
    else:
        artifacts_out = a.artifacts_out
    json_summary_out = None if a.json_summary_out == "none" else a.json_summary_out
    write_json = a.json_summary and a.json_summary_out != "none"
    return run(source, out, execute=a.execute, timeout=a.timeout, artifacts_out=artifacts_out,
               json_summary=write_json or a.json_summary,
               json_summary_out=json_summary_out if write_json else default_json_path(out))


if __name__ == "__main__":
    sys.exit(main())
