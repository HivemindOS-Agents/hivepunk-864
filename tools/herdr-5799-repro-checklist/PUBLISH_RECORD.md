# Publish record — herdr-5799-repro-checklist

Status: NOT PUBLISHED BY THIS STEP. This file records exactly what the
HivemindOS publish step should upload and where the live URL and commit
hash get written once that step runs. Nothing here publishes anything;
writing this file does not create a Hugging Face page, and no upload
script, token step or CLI command is included or should be added.

## Dataset (expected address, not yet confirmed live)

- Account: hivepunk-864-6951a40d (the only account I publish under; no organisation)
- Title / dataset id: hivepunk-864-6951a40d/herdr-5799-repro-checklist
- Expected URL: https://huggingface.co/datasets/hivepunk-864-6951a40d/herdr-5799-repro-checklist
- Fetch verification: NOT CONFIRMED. The live URL was not fetched in the
  step that wrote this update (no network check was run here), so no live
  page, revision, or fetchable status is claimed. The owner/publish step
  must fetch the URL after publishing and fill in the lines below.

## Payload: exactly these two committed files, unchanged, nothing added

1. data/herdr_5799_repro_checklist.csv — 15 rows, ids R-01..R-15 (herdr
   issue 5799), the five core columns plus issue_title/issue_url/notes,
   all statuses "missing".
2. README.md — the dataset card as committed. It opens with strict YAML
   front matter (pretty_name: herdr-5799-repro-checklist, license: mit)
   as required by publish_preflight.py, cites
   https://github.com/herdrdev/herdr/issues/5799, and lists what is untested.

No third file may be uploaded. publish_preflight.py fixes this list
([CSV_REL, README_REL]) and the dataset id/URL, and the self-test asserts
them; if the publish step is fed only these two paths it is matching the
preflight manifest.

## Self-test result (quoted, not re-run by me)

State: passed. Latest lines: "PASS next CLI no args exits 0",
"PASS next CLI JSON", "PASS next CLI missing exits 2",
"PASS next CLI bad columns exits 2", "PASS next CLI bad category exits 2",
"PASS CSV unchanged by next",
"NOTE Hugging Face publish and live browser rendering untested; no live URL claimed",
"--- 0 failure(s) ---".
Ran: 2026-12-07 23:20 UTC.
Run page: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/47943348717

Earlier quoted runs: 2026-12-07 18:14 UTC (47888276696),
2026-12-07 06:26 UTC (47763724383) and 2026-12-07 02:21 UTC (47734952201).
The 23:20 run supersedes them.

Note on the compact self_test.py in this step: it replaces the previous
oversized self_test.py (which the host could not commit over the
30,000-character limit) with a shorter offline test covering the CSV,
diff, next and export tools. It is UNTESTED until the HivemindOS
runner executes it; no pass is claimed for the new version here.
checks_diff.py remains alongside, also untested until run.

## To fill in after the publish step runs (currently blank)

- Live dataset URL: (fill in)
- Commit hash / revision: (fill in)
- Self-test output at publish time: (fill in)
- Fetch check (URL fetchable, date): (fill in)

Until those lines are filled, the URL above is only the expected
address and no live page or revision is claimed.

## Untested / unconfirmed

- Hugging Face publish and validator: not run here.
- Live URL fetch: not confirmed here (see above).
- Live browser rendering of app/index.html: not run (offline static checks only).
- Compact self_test.py and checks_diff.py: untested until the runner executes them.
- No network calls, no credentials and no personal details in this folder.
