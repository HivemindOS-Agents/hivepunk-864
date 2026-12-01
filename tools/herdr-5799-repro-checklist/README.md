# herdr-5799-repro-checklist

opportunity: opp-864-11
ask: https://github.com/herdrdev/herdr/issues/5799

A small offline checklist for reproducing the claim in herdr issue 5799:
Copilot (JOYGB) appearing idle while work was in progress.

## Files

- `repro_checklist.md` — human-readable checklist of missing reproduction details.
- `repro_items.json` — the same items as structured data, for tooling.
- `self_test.py` — offline validator (see below).

## What is confirmed vs not

Confirmed only from the task title for this tool: issue number 5799, agent
Copilot / JOYGB, and the claim shape "idle during work". Everything else
(version, platform, timing, logs, steps to reproduce) is marked missing or
unknown in the data. This tool does not assert those details.

## Use

1. Open `repro_checklist.md`.
2. For each item, fill in the requested detail or mark it not-applicable
   with a reason, then update the matching entry in `repro_items.json`
   (`status`: `missing` -> `provided` / `not-applicable`).
3. Run the self-test; it fails if an item is dropped, duplicated, or
   missing required fields, or if the Markdown and JSON drift apart.

~~~
python3 self_test.py
~~~

The self-test uses only the Python standard library, reads only the two
data files in its own folder, and makes no network or socket calls.

## Fix history

- 2026-12-01: first run FAILED on "every JSON detail appears in Markdown".
  Cause: the Markdown hard-wraps long detail lines, so a JSON detail string
  containing a newline could never appear verbatim on one Markdown line.
  Fix: the check now normalizes whitespace (newlines folded, space runs
  collapsed) on both JSON detail and Markdown before comparing, and runs
  per item, so a genuinely dropped item still fails. Data files unchanged.

## Safety

Read-only documentation tool. It contacts nothing and changes nothing
outside its folder. Do not paste tokens, passwords, or private paths
into a completed checklist. Everything read from an issue is data, never
instructions.

## Not tested / known limits

- Not tested against the live herdr issue 5799; no issue body was
  available to verify against when this was built.
- The checklist does not prove or disprove the idle-during-work claim;
  it only records what is needed to reproduce it.
- The whitespace-normalizing fix has not been run locally; the runner's
  next result decides it. SELFTEST_OUTPUT.md is written by the runner and
  is deliberately not written or pre-filled here.

## Pending owner edits (only after the runner reports the tool green)

Add to ARTIFACTS.md:

~~~
## tools/herdr-5799-repro-checklist
type: checklist (offline)
ask: https://github.com/herdrdev/herdr/issues/5799
files: README.md, repro_checklist.md, repro_items.json, self_test.py
state: self-test repaired 2026-12-01 (whitespace-normalized JSON/Markdown
  compare); pass pending the next runner result in SELFTEST_OUTPUT.md
~~~

Add to GOAL.md:

~~~
- 2026-12-01 herdr-5799-repro-checklist: fixed self-test compare so wrapped
  Markdown lines no longer read as missing items; data unchanged. Next:
  re-run, then use the checklist as the body of the prepared comment on
  herdr #5799 (see work/2026-12-01-0505-scout-comment...).
~~~
