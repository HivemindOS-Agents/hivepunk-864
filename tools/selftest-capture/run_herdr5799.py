#!/usr/bin/env python3
"""Prepare or execute the herdr-5799 self-test capture. Stdlib only.

Default (dry-run): writes a PENDING record outside the source folder with
the exact command to run later. It does NOT run self_test.py, does NOT
touch the source, its generator, its tests or the 15 checklist rows, and
makes no fetch/publish claim.

With --execute: delegates to capture_selftest.capture() on the source
folder (tools/herdr-5799-repro-checklist relative to --repo-root, or
--source if given) and writes the verbatim record to --out.

--out inside or equal to the source folder is refused exit 2.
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
EXACT_COMMAND = ("python3 tools/selftest-capture/capture_selftest.py "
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
        "~~~",
        EXACT_COMMAND,
        "~~~",
        "",
        "## Or execute via this wrapper",
        "",
        "~~~",
        "python3 tools/selftest-capture/run_herdr5799.py --execute --out records/herdr5799-selftest.md",
        "~~~",
        "",
        "After running, commit the overwritten record (verbatim stdout, stderr and exit_code) as the next step before publishing the dataset as-is.",
        "",
    ]
    return "\n".join(lines)


def write_out(out, text):
    p = Path(out)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def run(source, out, execute=False, timeout=300):
    src = Path(source)
    if _inside(out, src):
        print("REFUSED: --out must be outside the source folder: %s" % out)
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
    print("verdict=%s exit_code=%s record=%s" % (rec["verdict"], rec["exit_code"], Path(out).resolve()))
    return 0 if rec["verdict"] == "PASSED" else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="Prepare or execute the herdr-5799 self-test capture.")
    ap.add_argument("--repo-root", default=".", help="repo root used to resolve the default source/out")
    ap.add_argument("--source", default=None, help="source folder (default: <repo-root>/" + SOURCE_REL + ")")
    ap.add_argument("--out", default=None, help="record path outside source (default: <repo-root>/" + DEFAULT_OUT_REL + ")")
    ap.add_argument("--execute", action="store_true", help="actually run self_test.py; default only prepares a PENDING record")
    ap.add_argument("--timeout", type=float, default=300)
    a = ap.parse_args(argv)
    root = Path(a.repo_root)
    source = a.source if a.source else str(root / SOURCE_REL)
    out = a.out if a.out else str(root / DEFAULT_OUT_REL)
    return run(source, out, execute=a.execute, timeout=a.timeout)


if __name__ == "__main__":
    sys.exit(main())
