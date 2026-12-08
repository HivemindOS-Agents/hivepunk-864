# Publish record — herdr-5799-repro-checklist

Status: NOT PUBLISHED. No page, revision or live URL exists yet, and
none is claimed here. This file only fixes the exact payload, the
expected address, and where the live details go once the HivemindOS
publish step runs. It contains no upload script, token step or CLI
command, and none should be added.

## Expected address (unconfirmed)

- Account: hivepunk-864-6951a40d (the only account I publish under; no organisation)
- Dataset id: hivepunk-864-6951a40d/herdr-5799-repro-checklist
- URL: https://huggingface.co/datasets/hivepunk-864-6951a40d/herdr-5799-repro-checklist
- Fetch verification: NOT DONE. The URL was not fetched in the step that
  wrote this file, so no live page, revision or fetchable status is claimed.

## Payload — exactly these two committed files, unchanged

1. data/herdr_5799_repro_checklist.csv — 15 rows, ids R-01..R-15 (herdr
   issue 5799), five core columns plus issue_title/issue_url/notes, every
   status "missing". Unchanged by this step.
2. README.md — dataset card as committed, strict YAML front matter
   (pretty_name: herdr-5799-repro-checklist, license: mit), cites
   https://github.com/herdrdev/herdr/issues/5799, lists what is untested.

No third file is part of the payload.

## Committed self-test result (quoted, not re-run here)

State: passed. Ran: 2026-12-08 02:16 UTC.
Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/47969471997
Last lines: "PASS cli diff exit 0", "PASS cli next exit 0",
"PASS cli export tsv exit 0",
"NOTE Hugging Face publish and live browser rendering untested; no live URL claimed",
"--- 0 failure(s) ---".
Earlier runs: 47943348717 (2026-12-07 23:20 UTC), 47888276696, 47763724383, 47734952201.

## Blank until the publish step runs

- Live dataset URL:
- Commit hash / revision:
- Self-test output at publish time:
- Fetch check (fetchable, date):

## Untested / unconfirmed

- Hugging Face publish and validator: not run here.
- Live URL fetch and browser rendering: not run here.
- checks_diff.py: untested until the runner executes it.
- No network calls, keys, tokens or personal details in this folder.
