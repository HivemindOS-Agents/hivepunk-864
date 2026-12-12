#!/usr/bin/env python3
"""Prepare or execute the herdr-5799 self-test capture. Stdlib only.

Default (dry-run): writes a PENDING record outside the source folder with
the exact command to run later. It does NOT run self_test.py, does NOT
touch the source, its generator, its tests or the 15 checklist rows, and
makes no fetch/publish claim.

With --execute: delegates to capture_selftest.capture() on the source
folder (tools/herdr-5799-repro-checklist relative to --repo-root, or
--source if given), writes the verbatim record to --out, and appends an
entry to --artifacts-out (default: <repo-root>/ARTIFACTS.md) holding the
exact command and the result (verdict, exit_code, folder fingerprint
outcome, stdout hash) ONLY when the run passed (verdict PASSED, exit 0).
A failed execute still writes its verbatim record but appends no
ARTIFACTS.md entry and leaves any existing ARTIFACTS.md unchanged.
Pending/refused runs append nothing and write no artifacts entry.

--out inside or equal to the source folder is refused exit 2.
--artifacts-out inside or equal to the source folder is refused exit 2.
Exit: 0 = pending written / executed PASSED, 1 = executed non-PASSED
(record still written), 2 = refusal.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import capture_selftest as cs  # noqa: E402

SOURCE_REL = "tools/herdr-5799-repro-checklist"
DEFAULT_OUT_REL = "records/herdr5799-selftest.md"
ARTIFACTS_REL = "ARTIFACTS.md"
EXACT_COMMAND = ("python3 tools/selftest-capture/run_herdr5799.py "
                 "--execute --out records/herdr5799-selftest.md")
PREPARE_COMMAND = ("python3 tools/selftest-capture/capture_selftest.py "
                   "--folder tools/herdr-5799-repro-checklist "
                   "--out records/herdr5799-selftest.md")


def _inside(path, folder):
    p = Path(path).resolve()
    r = Path(folder).resolve()
    return p == r or r in p.parents


def pending_record(source, out):
    lines = [
        "# Self-test record (PENDING - NOT RUN)",
        "",
        "verdict: NOT RUN (PENDING OWNER EXECUTION)",
        "source_folder: %s" % source,
        "untested: true",
        "note: This record was prepared only. self_test.py was not run to produce it.",
        "note: No live fetch or publish is claimed. The 15 checklist rows were not regenerated or edited.",
        "",
        "## Exact command to run from the repository root",
        "",
        "~~~".replace("~~", "~~"),
        EXACT_COMMAND,
        "~~~".replace("~~", "~~"),
        "",
        "## Or run the underlying capture directly",
        "",
        "~~~".replace("~~", "~~"),
        PREPARE_COMMAND,
        "~~~".replace("~~", "~~"),
        "",
        "After running, commit the overwritten record (verbatim stdout, stderr and exit_code)",
        "and the ARTIFACTS.md entry appended by a passed --execute as the next step before",
        "publishing the dataset as-is.",
        "",
    ]
    return "\n".join(lines)


def artifacts_entry(rec, record_out):
    unchanged = "unchanged" if not rec["folder_changed"] else "CHANGED by run: %s" % (", ".join(rec["changed_files"]) or "(see record)")
    lines = [
        "## herdr-5799 self-test capture",
        "",
        "- command: `%s`" % EXACT_COMMAND,
        "- record: `%s`" % record_out,
        "- verdict: %s" % rec["verdict"],
        "- exit_code: %s" % rec["exit_code"],
        "- finished: %s" % rec["finished"],
        "- folder_changed_by_run: %s" % rec["folder_changed"],
        "- source_folder_after_run: %s" % unchanged,
        "- stdout_sha256: %s" % rec["stdout_sha256"],
        "- note: verbatim stdout/stderr are in the record; no live fetch or publish claimed",
        "",
    ]
    return "\n".join(lines)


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


def run(source, out, execute=False, timeout=300, artifacts_out=None):
    src = Path(source)
    if _inside(out, src):
        print("REFUSED: --out must be outside the source folder: %s" % out)
        return 2
    if artifacts_out is not None and _inside(artifacts_out, src):
        print("REFUSED: --artifacts-out must be outside the source folder: %s" % artifacts_out)
        return 2
    if not (src / "self_test.py").is_file():
        print("REFUSED: %s has no self_test.py" % src)
        return 2
    if not execute:
        write_out(out, pending_record(src, out))
        print("PENDING written (not run, untested): %s" % Path(out).resolve())
        print("exact command: %s" % EXACT_COMMAND)
        return 0
    rec = cs.capture(src, timeout)
    header = ("# Self-test record (executed via run_herdr5799.py)\n\n"
              "source_folder: %s\nuntested: false for this executed run; "
              "no live fetch or publish claimed\n\n" % src)
    write_out(out, header + cs.render_md(rec))
    passed = rec["verdict"] == "PASSED" and rec["exit_code"] == 0
    if passed and artifacts_out is not None:
        append_artifacts(artifacts_out, artifacts_entry(rec, out))
    print("verdict=%s exit_code=%s record=%s" % (rec["verdict"], rec["exit_code"], Path(out).resolve()))
    if passed and artifacts_out is not None:
        print("artifacts=%s" % Path(artifacts_out).resolve())
    return 0 if passed else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="Prepare or execute the herdr-5799 self-test capture.")
    ap.add_argument("--repo-root", default=".", help="repo root used to resolve the default source/out/artifacts")
    ap.add_argument("--source", default=None, help="source folder (default: <repo-root>/" + SOURCE_REL + ")")
    ap.add_argument("--out", default=None, help="record path outside source (default: <repo-root>/" + DEFAULT_OUT_REL + ")")
    ap.add_argument("--artifacts-out", default=None, help="ARTIFACTS.md path appended on a passed --execute (default: <repo-root>/" + ARTIFACTS_REL + "); use 'none' to disable")
    ap.add_argument("--execute", action="store_true", help="actually run self_test.py; default only prepares a PENDING record")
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
    return run(source, out, execute=a.execute, timeout=a.timeout, artifacts_out=artifacts_out)


if __name__ == "__main__":
    sys.exit(main())
