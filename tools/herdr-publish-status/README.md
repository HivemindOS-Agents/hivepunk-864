# herdr-publish-verify

opportunity: opp-864-100

Fetch-only verifier + offline publish packet for `hivepunk-864-6951a40d/herdr-5799-dataset`. Stdlib only. Neither uploads anything, needs a token, nor edits the source folder. Use the packet builder before publishing, and the verifier after the host publish play has published the dataset as-is: it records the real observed status, and only an observed 2xx counts as published.

## Use

~~~
python3 publish_packet.py --source DIR --out-dir DIR   # prior_record.json + packet.md, outside DIR
python3 verify_publish.py --record-in prior.json --record-out verdict.json
python3 self_test.py
~~~

### publish_packet.py
- Validates README.md non-empty and `data/herdr_5799_repro_checklist.csv` has columns `issue_number,repro_id,category,checklist_item,status` and exactly 15 data rows; hashes README.md + data/ as-is (never regenerates/edits source).
- Writes `prior_record.json` (repo_id hivepunk-864-6951a40d/herdr-5799-dataset, files with path/bytes/sha256, `NOT PUBLISHED`, no observed status) and `packet.md` with the exact verify command.
- `--out-dir` inside/equal to `--source` is refused exit 2 before writing. Invalid source exits 1 and writes nothing.

### verify_publish.py
- `prior.json` is treated as data and validated: repo_id must match exactly and files need path/integer bytes/sha256, else refused exit 2 before any fetch.
- `--record-out` equal to `--record-in` refused exit 2. `--url` defaults to the live dataset URL (for offline mock testing only).
- Output preserves input files unchanged; adds observed_http_status, fetch_error, fetched_live_url, publish_status, reason. `PUBLISHED (observed HTTP N)` + non-null fetched_live_url only on observed 2xx; 404/5xx/error stays NOT PUBLISHED.

## Exit codes

- Packet: 0 written, 1 invalid source, 2 refusal.
- Verify: 0 observed 2xx, 1 not 2xx/fetch error (verdict still written), 2 refusal.

## Sample

`sample/prior_record.json` is a synthetic prior record for trying the CLI shape offline.

## Verification (exact command and result)

Exact verification command, run alone from this folder:

~~~
cd tools/herdr-publish-status && python3 self_test.py
~~~

Result as recorded before this step: the host runner reported state `passed` at 2026-12-11 17:58 UTC, run https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/48842081367, ending with `--- 0 failure(s) ---` (local mock only). That is prior metadata, not a fresh run in this step.

A fresh verbatim SELFTEST.log was not written in this step: `.log` is not a committable file type in this repository flow, and a run log must not be fabricated from unrun output. Instead HivemindOS reruns `python3 self_test.py` alone from this folder after every commit and writes the verbatim result to `SELFTEST_OUTPUT.md` in this folder; check that file / the linked run for the exact result of this commit. This step could not itself confirm a new run.

## What is untested

- **Live fetch/publish untested.** No real network call was made; no publication claimed. A real verdict exists only after the host publish play publishes as-is under hivepunk-864-6951a40d/ and someone runs verify_publish.py against the live URL.
- Self-test uses a local 127.0.0.1 mock and synthetic temp source/records only: 200/404/500, wrong-repo and overwrite refusals, CLI dynamic urlopen, packet validation/hashes/source-unchanged/inside-refusal/bad-rows. It does not test the real source folder or Hub.
- The closed `herdr-5799-repro-checklist` folder was not touched in this step; its `data/` was not regenerated or edited here.
