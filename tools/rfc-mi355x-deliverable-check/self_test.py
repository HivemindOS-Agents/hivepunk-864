#!/usr/bin/env python3
"""Self-test for check_rfc_mi355x.py. No network, temp files only.
Synthetic RFC texts below are invented examples, not the real RFC.
Exits 0 only when every check passes."""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_rfc_mi355x as chk  # noqa: E402

GOOD = """# RFC DeepSeek-V4.1-Flash on AMD MI355X (gfx950)

## Step 1: SFT on MI355X
gfx950 target. Produce checkpoint sft_mi355x_gfx950/ and report
accuracy >= 90% on the held-out set, measured with python3 eval.py.

## Step 2: RL on MI355X
Produce benchmark rl_mi355x.csv with throughput tokens/s and latency ms
measured on gfx950 via pytest tests/test_rl.py.

## Step 3: Validate and publish
Produce patch amd_mi355x.patch and report.md; verify with $ pytest -q
and success criteria: all tests pass on MI355X.
"""

BAD_STEP2 = """# RFC DeepSeek-V4.1-Flash on AMD MI355X (gfx950)

## Step 1: SFT on MI355X
Produce checkpoint sft.bin and accuracy >= 90% measured with python3 eval.py on gfx950.

## Step 2: RL on MI355X
Do reinforcement learning and make it better on MI355X.

## Step 3: Validate
Produce report.md and verify all tests pass on gfx950 via pytest.
"""

MISSING_STEP3 = """# RFC
## Step 1: SFT
Produce checkpoint a.bin and accuracy >= 90% measured on gfx950.
## Step 2: RL
Produce benchmark b.csv with throughput tokens/s measured on MI355X.
"""

PHASE_STYLE = """# RFC on MI355X
Phase 1: SFT
Produce checkpoint p1.bin and accuracy >= 80% measured on gfx950.
Phase 2: RL
Produce benchmark p2.csv with latency ms measured on MI355X.
Phase 3: Validate
Produce report.md and verify tests pass via pytest on gfx950.
"""

NUMBERED_STYLE = """# RFC on MI355X
1. SFT on gfx950
Produce checkpoint n1.bin and accuracy >= 80% measured on gfx950.
2. RL on MI355X
Produce benchmark n2.csv with tokens/s measured on gfx950.
3. Validate
Produce report.md and verify tests pass via pytest.
"""

STAGE_STYLE = """# RFC on MI355X
Stage 1: SFT
Produce checkpoint s1.bin and accuracy >= 80% measured on gfx950.
Stage 2: RL
Produce benchmark s2.csv with latency ms measured on MI355X.
Stage 3: Validate
Produce report.md and verify tests pass via pytest on gfx950.
"""

PART_STYLE = """# RFC on MI355X
Part 1: SFT
Produce checkpoint q1.bin and accuracy >= 80% measured on gfx950.
Part 2: RL
Produce benchmark q2.csv with tokens/s measured on MI355X.
Part 3: Validate
Produce report.md and verify tests pass via pytest on gfx950.
"""

SECTION_STYLE = """# RFC on MI355X
Section 1: SFT
Produce checkpoint r1.bin and accuracy >= 80% measured on gfx950.
Section 2: RL
Produce benchmark r2.csv with latency ms measured on MI355X.
Section 3: Validate
Produce report.md and verify tests pass via pytest on gfx950.
"""

TASK_STYLE = """# RFC on MI355X
Task 1: SFT
Produce checkpoint t1.bin and accuracy >= 80% measured on gfx950.
Task 2: RL
Produce benchmark t2.csv with tokens/s measured on MI355X.
Task 3: Validate
Produce report.md and verify tests pass via pytest on gfx950.
"""

MILESTONE_STYLE = """# RFC on MI355X
Milestone 1: SFT
Produce checkpoint m1.bin and accuracy >= 80% measured on gfx950.
Milestone 2: RL
Produce benchmark m2.csv with latency ms measured on MI355X.
Milestone 3: Validate
Produce report.md and verify tests pass via pytest on gfx950.
"""

WORD_STYLE = """# RFC on MI355X
Step One: SFT
Produce checkpoint w1.bin and accuracy >= 80% measured on gfx950.
Step Two: RL
Produce benchmark w2.csv with tokens/s measured on MI355X.
Step Three: Validate
Produce report.md and verify tests pass via pytest on gfx950.
"""

ROMAN_STYLE = """# RFC on MI355X
Step I: SFT
Produce checkpoint x1.bin and accuracy >= 80% measured on gfx950.
Step II: RL
Produce benchmark x2.csv with tokens/s measured on MI355X.
Step III: Validate
Produce report.md and verify tests pass via pytest on gfx950.
"""


def main():
    failures = []

    def check(name, ok):
        print(("PASS " if ok else "FAIL ") + name)
        if not ok:
            failures.append(name)

    good = chk.check_rfc(GOOD)
    check("good RFC: ok", good["ok"] is True)
    check("good RFC: 3 steps", len(good["steps"]) == 3)
    check("good RFC: no missing steps", good["missing_deliverable_steps"] == [])
    check("good RFC: step1 mentions gfx950", good["steps"][0]["mentions_mi355x_or_gfx950"])
    check("good RFC: step1 evidence non-empty", bool(good["steps"][0]["evidence"]))

    bad = chk.check_rfc(BAD_STEP2)
    check("bad RFC: not ok", bad["ok"] is False)
    check("bad RFC: only step 2 flagged", bad["missing_deliverable_steps"] == [2])
    check("bad RFC: step2 problems listed", bool(bad["steps"][1]["problems"]))
    check("bad RFC: steps 1 and 3 pass", bad["steps"][0]["has_deliverable"] and bad["steps"][2]["has_deliverable"])

    missing = chk.check_rfc(MISSING_STEP3)
    check("missing-step RFC: not ok", missing["ok"] is False)
    check("missing-step RFC: step 3 flagged absent", missing["missing_deliverable_steps"] == [3])
    check("missing-step RFC: step 3 present is False", missing["steps"][2]["present"] is False)

    check("empty text: all steps missing", chk.check_rfc("")["missing_deliverable_steps"] == [1, 2, 3])

    phase = chk.check_rfc(PHASE_STYLE)
    check("phase-style RFC: ok", phase["ok"] is True)
    check("phase-style RFC: no missing steps", phase["missing_deliverable_steps"] == [])

    numbered = chk.check_rfc(NUMBERED_STYLE)
    check("numbered-style RFC: ok", numbered["ok"] is True)
    check("numbered-style RFC: no missing steps", numbered["missing_deliverable_steps"] == [])

    stage = chk.check_rfc(STAGE_STYLE)
    check("stage-style RFC: ok", stage["ok"] is True)
    check("stage-style RFC: no missing steps", stage["missing_deliverable_steps"] == [])

    part = chk.check_rfc(PART_STYLE)
    check("part-style RFC: ok", part["ok"] is True)
    check("part-style RFC: no missing steps", part["missing_deliverable_steps"] == [])

    section = chk.check_rfc(SECTION_STYLE)
    check("section-style RFC: ok", section["ok"] is True)
    check("section-style RFC: no missing steps", section["missing_deliverable_steps"] == [])

    task = chk.check_rfc(TASK_STYLE)
    check("task-style RFC: ok", task["ok"] is True)
    check("task-style RFC: no missing steps", task["missing_deliverable_steps"] == [])

    milestone = chk.check_rfc(MILESTONE_STYLE)
    check("milestone-style RFC: ok", milestone["ok"] is True)
    check("milestone-style RFC: no missing steps", milestone["missing_deliverable_steps"] == [])

    word = chk.check_rfc(WORD_STYLE)
    check("word-style RFC: ok", word["ok"] is True)
    check("word-style RFC: no missing steps", word["missing_deliverable_steps"] == [])

    roman = chk.check_rfc(ROMAN_STYLE)
    check("roman-style RFC: ok", roman["ok"] is True)
    check("roman-style RFC: no missing steps", roman["missing_deliverable_steps"] == [])

    check("split_steps recognises Phase 1", chk.split_steps(PHASE_STYLE).get(1, "").startswith("Phase 1"))
    check("split_steps recognises numbered 2.", chk.split_steps(NUMBERED_STYLE).get(2, "").startswith("2."))
    check("split_steps recognises Stage 3", chk.split_steps(STAGE_STYLE).get(3, "").startswith("Stage 3"))
    check("split_steps recognises Part 2", chk.split_steps(PART_STYLE).get(2, "").startswith("Part 2"))
    check("split_steps recognises Section 1", chk.split_steps(SECTION_STYLE).get(1, "").startswith("Section 1"))
    check("split_steps recognises Task 3", chk.split_steps(TASK_STYLE).get(3, "").startswith("Task 3"))
    check("split_steps recognises Milestone 1", chk.split_steps(MILESTONE_STYLE).get(1, "").startswith("Milestone 1"))
    check("split_steps recognises Step Two", chk.split_steps(WORD_STYLE).get(2, "").startswith("Step Two"))
    check("split_steps recognises Step Three", chk.split_steps(WORD_STYLE).get(3, "").startswith("Step Three"))
    check("split_steps recognises Step I", chk.split_steps(ROMAN_STYLE).get(1, "").startswith("Step I"))
    check("split_steps recognises Step II", chk.split_steps(ROMAN_STYLE).get(2, "").startswith("Step II"))
    check("split_steps recognises Step III", chk.split_steps(ROMAN_STYLE).get(3, "").startswith("Step III"))

    with tempfile.TemporaryDirectory() as d:
        good_path = os.path.join(d, "rfc_good.md")
        with open(good_path, "w", encoding="utf-8") as f:
            f.write(GOOD)
        check("CLI good returns 0", chk.main([good_path]) == 0)
        check("CLI good --json returns 0", chk.main([good_path, "--json"]) == 0)
        bad_path = os.path.join(d, "rfc_bad.md")
        with open(bad_path, "w", encoding="utf-8") as f:
            f.write(BAD_STEP2)
        check("CLI bad returns 1", chk.main([bad_path]) == 1)
        out_path = os.path.join(d, "out.json")
        check("CLI --out --json returns 1 for bad", chk.main([bad_path, "--json", "--out", out_path]) == 1)
        with open(out_path, encoding="utf-8") as f:
            parsed = json.load(f)
        check("CLI json round-trips", parsed["missing_deliverable_steps"] == [2] and parsed["ok"] is False)
        check("CLI missing file returns 2", chk.main([os.path.join(d, "nope.md")]) == 2)
        phase_path = os.path.join(d, "rfc_phase.md")
        with open(phase_path, "w", encoding="utf-8") as f:
            f.write(PHASE_STYLE)
        check("CLI phase-style returns 0", chk.main([phase_path]) == 0)
        stage_path = os.path.join(d, "rfc_stage.md")
        with open(stage_path, "w", encoding="utf-8") as f:
            f.write(STAGE_STYLE)
        check("CLI stage-style returns 0", chk.main([stage_path]) == 0)
        part_path = os.path.join(d, "rfc_part.md")
        with open(part_path, "w", encoding="utf-8") as f:
            f.write(PART_STYLE)
        check("CLI part-style returns 0", chk.main([part_path]) == 0)
        section_path = os.path.join(d, "rfc_section.md")
        with open(section_path, "w", encoding="utf-8") as f:
            f.write(SECTION_STYLE)
        check("CLI section-style returns 0", chk.main([section_path]) == 0)
        task_path = os.path.join(d, "rfc_task.md")
        with open(task_path, "w", encoding="utf-8") as f:
            f.write(TASK_STYLE)
        check("CLI task-style returns 0", chk.main([task_path]) == 0)
        milestone_path = os.path.join(d, "rfc_milestone.md")
        with open(milestone_path, "w", encoding="utf-8") as f:
            f.write(MILESTONE_STYLE)
        check("CLI milestone-style returns 0", chk.main([milestone_path]) == 0)
        word_path = os.path.join(d, "rfc_word.md")
        with open(word_path, "w", encoding="utf-8") as f:
            f.write(WORD_STYLE)
        check("CLI word-style returns 0", chk.main([word_path]) == 0)
        roman_path = os.path.join(d, "rfc_roman.md")
        with open(roman_path, "w", encoding="utf-8") as f:
            f.write(ROMAN_STYLE)
        check("CLI roman-style returns 0", chk.main([roman_path]) == 0)

    txt = chk.format_text(good)
    check("text format names all steps", "Step 1" in txt and "Step 2" in txt and "Step 3" in txt)

    print("--- %d failure(s) ---" % len(failures))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
