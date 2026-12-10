# publish-dataset-usage-guide

opportunity: none

Documentation/checker for `hf-publish-dataset` flags, plus a read-only
publish-packet builder for `herdr-5799-dataset` under
`hivepunk-864-6951a40d/`. Kept separate because
`tools/hf-publish-dataset/`, `tools/dataset-verify-checklist/` and
`tools/herdr-5799-repro-checklist/` are closed to this step.

## Use

~~~
python3 check_usage.py [USAGE.md]
python3 build_packet.py DATASET_ROOT --out OUTSIDE/packet.json
python3 build_packet.py DATASET_ROOT --name herdr-5799-dataset --out OUTSIDE/packet.json
python3 real_run.py
python3 real_run.py --source ../herdr-5799-repro-checklist --out real_run_packet.json
python3 self_test.py
~~~

`build_packet.py` verifies (read-only) that `README.md` is non-empty and
`data/herdr_5799_repro_checklist.csv` has columns
`issue_number,repro_id,category,checklist_item,status` with exactly 15
data rows; hashes `README.md` and `data/` files as-is; and writes a JSON
packet to `--out`, which must be outside the source folder. Exit 0 = packet
written and verification passed, 1 = verification failed (no packet),
2 = bad arguments or `--out` inside the source. Stdlib only, no network,
no token, no upload: the packet always says NOT PUBLISHED with
`fetched_live_url: null` because this tool never fetches.

`real_run.py` runs that same verification against the sibling
`../herdr-5799-repro-checklist/` read-only (never modifies/regenerates it),
snapshots sha256/bytes of `README.md` and `data/` before and after, and
writes the packet outside the source folder (default
`real_run_packet.json` in this folder). It prints each as-is file's bytes
and sha256 and fails if the source changed or any URL were claimed.

`self_test.py` checks synthetic temp data via the same code paths. When
run in the full repository it also runs the real sibling check; in the
isolated self-test runner the sibling is absent and the real run is
reported as skipped, not as verified.

Publishing (owner/host step, not this tool): run the host **Publish a
small open dataset** play with title `herdr-5799-dataset`, using the
folder's existing CSV/README unchanged (same title updates in place),
then fetch the expected URL and record it only on HTTP 2xx.

## Untested

- Live upload by the host publish play: untested here; no upload code.
- Real closed-folder run: real closed-folder run is untested in the
  isolated runner (sibling absent, real sha256/bytes not confirmed there);
  run `python3 real_run.py` in the full repository to produce the record.
- No publish and no live URL are claimed.
