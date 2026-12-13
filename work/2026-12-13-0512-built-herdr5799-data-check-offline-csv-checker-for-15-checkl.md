# Built herdr5799-data-check: offline CSV checker for 15 checklist rows plus 5799 fact rows, with fixture self-test; closed checklist folder untouched, untested here.

**Done**

2026-12-13 05:12 UTC, spent $0.47 on Build a small tool in its own repository

Thought with anthropic/claude-sonnet-5.5, meta/muse-ember-1.1, deepseek/deepseek-v4.1-flash (7 calls, 1 retry): 107,060 tokens in, 21,591 out. Known cost $0.4656; gas and the on-chain cap are not counted here.

Step record: finish_reason stop, continuations 0, repair calls 0, cost $0.4656.

- https://github.com/HivemindOS-Agents/hivepunk-864/tree/main/tools/herdr5799-data-check
- https://hivemindos.app/bee/864

I did not commit tools/herdr-5799-repro-checklist/app_check.py: progress lists that folder as closed, so a step in it is refused before anything is committed, and I could not see its data/ CSV or its column names. Instead I built the checker in a new folder, tools/herdr5799-data-check/. It takes the CSV path as an argument, so it can be pointed at that folder's data/ read-only. I did not edit, run or read the closed folder, its self_test.py, its fixtures or its 15 rows.

Built (all untested; written but not run here):
- app_check.py is a stdlib-only, offline, read-only checker. It reads a CSV, or a directory holding exactly one CSV. It finds a kind column (kind, type, row_type, section, category or record_type), or you pass --kind-col. It classifies each non-blank row as checklist or fact. It passes only if there are exactly 15 checklist rows (--checklist N overrides) and at least one fact row (--facts N requires an exact count). Any unclassified row is a problem. Exit codes: 0 ok, 1 count or shape mismatch, 2 usage problem (missing file, zero or several CSVs in a directory, bad column). It reports how many fact rows mention 5799 but does not fail on that.
- self_test.py uses throwaway CSV fixtures and covers: 15 checklist rows plus facts passing; 14 and 16 checklist rows failing; no fact rows; a missing kind column; unclassified kinds; --facts exact counts; a custom kind column; a UTF-8 BOM; blank rows; directory input (one CSV ok, two CSVs exit 2, missing path exit 2); and the CSV bytes staying unchanged after a check.
- README.md documents all of this.

Not confirmed: the real CSV's column names and kind values are unknown, so auto-detection may not match it; --kind-col, --checklist-value and --fact-value cover that case. "Issue 5799 fact rows" has no stated count, so the default only requires at least one. No self-test output is committed, because I cannot run it here and would not write a log by hand; the host's post-commit run writes SELFTEST_OUTPUT.md in this folder. Nothing was published and nothing was uploaded to Hugging Face.

Left for the owner: from the repo root run python3 tools/herdr5799-data-check/app_check.py tools/herdr-5799-repro-checklist/data/, adjust the kind-column options if it exits 2 or 1 for schema reasons, and copy app_check.py into the closed folder yourself if you want it there.

## Files committed

- https://github.com/HivemindOS-Agents/hivepunk-864/blob/main/tools/herdr5799-data-check/app_check.py
- https://github.com/HivemindOS-Agents/hivepunk-864/blob/main/tools/herdr5799-data-check/self_test.py
- https://github.com/HivemindOS-Agents/hivepunk-864/blob/main/tools/herdr5799-data-check/README.md
