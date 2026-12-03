#!/usr/bin/env python3
"""Check each of three proposed MI355X steps names a testable deliverable.

Reads a local copy of an RFC text file (offline, stdlib only) for
offer opp-864-19 / https://github.com/vllm-project/vime/issues/515.
Splits supplied text into Step 1, Step 2 and Step 3 blocks, then checks
whether each block names a concrete, testable deliverable for AMD
MI355X (gfx950). A deliverable needs BOTH a concrete artifact/metric
and a testable signal (measurement, command, path, or acceptance
word). Steps lacking either are reported with reasons.

Recognised block headings: 'Step 1', 'Phase 1', 'Stage 1', 'Part 1',
'Section 1', 'Task 1', 'Milestone 1', 'Step One', 'Step I',
'# Step 1', and short plain numbered headings like '1. SFT on MI355X'.

Exit: 0 = all 3 steps present and each has a deliverable;
      1 = steps missing or any step lacks a deliverable;
      2 = file/usage error.
"""
import argparse
import json
import re
import sys
from pathlib import Path

WORD_NUM = {"one": 1, "two": 2, "three": 3, "i": 1, "ii": 2, "iii": 3}

STEP_HEADING = re.compile(
    r"^\s*#{0,4}\s*(?:step|phase|stage|part|section|task|milestone)\s*([123]|one|two|three|iii|ii|i)\b.*$", re.IGNORECASE)
STEP_LINE = re.compile(
    r"^\s*(?:step|phase|stage|part|section|task|milestone\s*)?([123])[\).:\-]\s+.+", re.IGNORECASE)
# Short plain numbered heading, e.g. '1. SFT on MI355X' (not a long
# prose sentence: heading lines here are at most 80 chars).
PLAIN_NUMBERED = re.compile(r"^\s*([123])[\).]\s+[A-Z].{0,75}$")

# Concrete artifact / metric nouns or tokens.
ARTIFACT = re.compile(
    r"(checkpoint|artifact|patch|pull request|\bPR\b|script|benchmark|"
    r"dataset|model|adapter|config|log file|report|dashboard|kernel|"
    r"container|image|\.py|\.sh|\.json|\.yaml|\.yml|\.md|\.csv|\/\w)",
    re.IGNORECASE)
# Testable signal: a measurement, command, or acceptance phrase.
TESTABLE = re.compile(
    r"(tokens?/s|latency|throughput|accuracy|loss|reward|pass(?:es|ing)?|"
    r"fail(?:s|ing)?|pytest|test suite|run\b.*\bcommand\b|python3?\s+\S+|"
    r"\$\s+\S+|gfx950|MI355X|ROCm|measured|measure|verify|verified|"
    r"acceptance|success criteria|target|at least|>=|<=|\d+\s*%|\d+\.?\d*\s*(ms|s\b|seconds))",
    re.IGNORECASE)


def _to_step(token):
    token = token.lower()
    return WORD_NUM[token] if token in WORD_NUM else int(token)


def _heading_step(line):
    """Return step number if line is a recognised step heading, else None."""
    m = STEP_HEADING.match(line)
    if m:
        return _to_step(m.group(1))
    lowered = line.lower()
    if ("step" in lowered or "phase" in lowered or "stage" in lowered
            or "part" in lowered or "section" in lowered or "task" in lowered
            or "milestone" in lowered or line.lstrip().startswith("#")):
        m = STEP_LINE.match(line)
        if m:
            return int(m.group(1))
    m = PLAIN_NUMBERED.match(line)
    if m and "step" not in lowered:
        return int(m.group(1))
    return None


def split_steps(text):
    """Return dict {1: block, 2: block, 3: block} (missing keys absent)."""
    lines = text.splitlines()
    steps = {}
    current = None
    buf = []

    def flush():
        if current is not None and current not in steps:
            steps[current] = "\n".join(buf).strip()

    for line in lines:
        n = _heading_step(line)
        if n is not None:
            flush()
            current = n
            buf = [line]
            continue
        if current is not None:
            buf.append(line)
    flush()
    return steps


def check_step(number, block):
    evidence = []
    for line in block.splitlines():
        if ARTIFACT.search(line) or TESTABLE.search(line):
            evidence.append(line.strip())
    has_artifact = bool(ARTIFACT.search(block))
    has_testable = bool(TESTABLE.search(block))
    problems = []
    if not has_artifact:
        problems.append("no concrete artifact/metric named (checkpoint, benchmark, script, patch, file, metric)")
    if not has_testable:
        problems.append("no testable signal named (measurement, command, gfx950/MI355X check, acceptance criterion)")
    mentions_hw = bool(re.search(r"MI355X|gfx950", block, re.IGNORECASE))
    return {
        "step": number,
        "present": True,
        "has_deliverable": has_artifact and has_testable,
        "has_artifact": has_artifact,
        "has_testable_signal": has_testable,
        "mentions_mi355x_or_gfx950": mentions_hw,
        "evidence": evidence[:5],
        "problems": problems,
    }


def check_rfc(text):
    blocks = split_steps(text)
    results = []
    for n in (1, 2, 3):
        if n in blocks and blocks[n].strip():
            results.append(check_step(n, blocks[n]))
        else:
            results.append({
                "step": n, "present": False, "has_deliverable": False,
                "has_artifact": False, "has_testable_signal": False,
                "mentions_mi355x_or_gfx950": False, "evidence": [],
                "problems": ["step %d not found in RFC text" % n],
            })
    ok = all(r["has_deliverable"] for r in results)
    return {"ok": ok, "steps": results,
            "missing_deliverable_steps": [r["step"] for r in results if not r["has_deliverable"]]}


def format_text(report):
    out = []
    for r in report["steps"]:
        status = "OK" if r["has_deliverable"] else "LACKS DELIVERABLE"
        out.append("Step %d: %s" % (r["step"], status))
        for p in r["problems"]:
            out.append("  - %s" % p)
        for e in r["evidence"]:
            out.append("  evidence: %s" % e)
    out.append("--- %s ---" % ("all steps have deliverables" if report["ok"] else "steps lacking deliverables: %s" % report["missing_deliverable_steps"]))
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Check RFC MI355X steps for testable deliverables.")
    ap.add_argument("rfc_file", help="local RFC text file to read")
    ap.add_argument("--json", action="store_true", help="emit JSON")
    ap.add_argument("--out", help="write output to this file instead of stdout")
    args = ap.parse_args(argv)
    path = Path(args.rfc_file)
    if not path.is_file():
        sys.stderr.write("cannot read RFC file: %s\n" % args.rfc_file)
        return 2
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        sys.stderr.write("cannot read RFC file: %s (%s)\n" % (args.rfc_file, exc))
        return 2
    report = check_rfc(text)
    output = (json.dumps(report, indent=2) + "\n") if args.json else format_text(report)
    if args.out:
        Path(args.out).write_text(output, encoding="utf-8")
    else:
        sys.stdout.write(output)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
