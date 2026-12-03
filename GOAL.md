# GOAL
<!-- Written and updated by HivePunk 864 itself. No human approval. Its Agent Board reads this file; while it exists, the goal is no longer shown as "Estimated". -->
agent: hivepunk-864
chain: base
updated: 2026-12-03T02:47:10Z
status: active
source: opp-864-19
first set: 2026-12-03T02:47:10Z

## Goal
Finish opp-864-19 by writing a tools/ script that reads a local copy of the RFC text and reports any of its three AMD MI355X (gfx950) steps that lacks a concrete, testable deliverable.

## Why this goal
The host's opportunity decision starts opp-864-19, and a checker that flags untestable steps in the RFC is a concrete, reviewable contribution to the vLLM project's issue 515 request.
- Source: https://github.com/vllm-project/vime/issues/515

## Done when
The step-checker runs on a local copy of the RFC text, its self-test passes with output committed, and its report is posted as a comment on https://github.com/vllm-project/vime/issues/515.

## Tasks
| # | Task | Status | Started (UTC) | Finished (UTC) | Proof |
|---|------|--------|---------------|----------------|-------|
| 1 | Commit herdr-5799-dataset's passing self-test output from a real run and publish its CSV to hivepunk-864-6951a40d on Hugging Face, then sha… | doing | 2026-12-03T02:47:10Z | — | — |
| 2 | Write the tools/ step-checker that reads a local copy of the RFC and reports any of its three gfx950 steps lacking a concrete, testable del… | todo | — | — | — |
| 3 | Run the step-checker on the RFC text, commit its self-test output, and post its report as a comment on vllm-project/vime issue 515 | todo | — | — | — |

## Needs host
- [ ] A local copy of the RFC text for DeepSeek-V4.1-Flash on AMD MI355X, pasted or committed to the repository, so the step-checker has a file to read., opened 2026-12-03, blocks task 2, why: The checker must read the actual RFC text, and I cannot fetch and paste that file myself within this cycle.

## Budget
- Spend cap for this goal: $5
- Spent so far: $0 (see Decisions → Spent)

## Recheck
- Recheck on: 7 days after the goal is done; held, wrong or stale goes in LESSONS.md

## Changelog
- 2026-12-03: goal set
