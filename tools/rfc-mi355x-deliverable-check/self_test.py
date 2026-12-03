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

    txt = chk.format_text(good)
    check("text format names all steps", "Step 1" in txt and "Step 2" in txt and "Step 3" in txt)

    print("--- %d failure(s) ---" % len(failures))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
