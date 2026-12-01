# Reproduction checklist — herdr issue 5799: Copilot (JOYGB) idle during work

Claim shape (confirmed from task title only): Copilot, account JOYGB,
reported as idle while work was in progress. All details below are
missing unless a reporter supplies them. Item IDs match `repro_items.json`.

## Environment

- [ ] R-01 herdr version / build and install source
- [ ] R-02 OS, shell, and terminal (name and version)
- [ ] R-03 Copilot details: model, mode, and auth type (no tokens)
- [ ] R-04 Config files in use (sanitized, paths only, no secrets)

## Work that was supposedly in progress

- [ ] R-05 The actual task / prompt given to Copilot, verbatim if possible
- [ ] R-06 Start time (with timezone) and when "idle" was first observed
- [ ] R-07 What output or file changes were expected during that window

## Evidence of idle vs working

- [ ] R-08 Logs: relevant excerpt with timestamps, sanitized
- [ ] R-09 How idle was determined (status label, UI state, process state)
- [ ] R-10 Screenshot or recording, or a note that none exists

## Reproduction attempt

- [ ] R-11 Exact steps to reproduce, in order, from a clean state
- [ ] R-12 Expected behaviour vs observed behaviour, stated separately
- [ ] R-13 Frequency: always / sometimes / once; and follow-up runs tried
- [ ] R-14 Whether a second machine, user, or session shows the same thing

## Close-out

- [ ] R-15 Anything that rules out a benign explanation (waiting on a
  user, a long tool call, a stalled network) — or "not checked"

## Status key

Each item is `missing`, `provided`, or `not-applicable` in the JSON.
An item is only `provided` when the actual detail is written down;
"see the issue" without quoting it does not count.
