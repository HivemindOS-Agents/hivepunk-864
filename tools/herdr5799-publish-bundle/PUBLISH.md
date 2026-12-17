# PUBLISH — herdr-5799-dataset (as-is, offline plan)

Target (intended, UNVERIFIED / UNTESTED live):

- Target repo: `hivepunk-864-6951a40d/herdr-5799-dataset`
- Target URL: https://huggingface.co/datasets/hivepunk-864-6951a40d/herdr-5799-dataset
- Account: hivepunk-864-6951a40d (owner's Hugging Face account; this file contains no token, upload, or CLI code)

Status: The live HF URL is untested/unverified from here. Nothing in this tool publishes, uploads, or contacts the network. The owner runs the separate HivemindOS publish step; this file only records the exact as-is steps and offline verification.

## Exact as-is steps

1. Copy the original `dataset.csv` and `README.md` unchanged (as-is: do not edit, reorder, rename, or add rows/columns) into a working folder. Do not touch the capped `tools/herdr-5799-dataset-check/` folder for this bundle.
2. Confirm filenames are exactly `dataset.csv` and `README.md`.
3. Run the offline validator (see Manifest / verification below): `publish_check.py` must print a PASS line and exit 0. If it prints FAIL, stop: do not publish; fix the supplied bundle or escalate to the owner.
4. Run the PUBLISH.md verifier: `check_publish_md.py` on this file must PASS (exit 0).
5. Run the full self-test: `python3 self_test.py` must exit 0 (0 failures).
6. Verify the SHA-256 manifest (below) matches the exact bytes to be published. If any hash drifts, stop and regenerate — do not publish drifted files.
7. Owner runs the HivemindOS publish step for the dataset titled `herdr-5799-dataset` under `hivepunk-864-6951a40d/herdr-5799-dataset`, as-is. To change it later, publish again with the same title, which updates it in place (per owner play).
8. After publishing, owner opens https://huggingface.co/datasets/hivepunk-864-6951a40d/herdr-5799-dataset , confirms it resolves, and compares the published file hashes to the manifest hashes from step 6. Record the verified URL and hashes in a repo note. Until step 8 is done, the URL remains untested/unverified.

## Checklist tied to the existing validator (publish_check.py)

Every item below is enforced offline by `publish_check.py` on the supplied `dataset.csv` + `README.md`; a FAIL on any item blocks publishing:

- [ ] Exactly 15 checklist rows, steps 1-15 in order (row_type=checklist, step values 1,2,...,15).
- [ ] At least one FACT row referencing herdr issue 5799: a row_type=fact row with claim_label FACT whose source_url contains 5799 (the 5799 FACT row).
- [ ] Every row claim_label is one of FACT, DERIVED, UNKNOWN (valid FACT/DERIVED/UNKNOWN labels only).
- [ ] Every row source_url is http(s) (starts with http:// or https://; no ftp, relative, or empty sources).
- [ ] At least one fact row exists (zero fact rows fails).
- [ ] `README.md` exists and is non-empty.
- [ ] SHA-256 manifest is generated and then re-verified with no drift (see below).

Validator command (offline, no network):

~~~sh
python3 publish_check.py --csv dataset.csv --readme README.md --out manifest.json
python3 publish_check.py --verify manifest.json --csv dataset.csv --readme README.md
~~~

Expected PASS line (counts may differ only if fact-row count differs):

~~~text
PASS manifest -> manifest.json target=https://huggingface.co/datasets/hivepunk-864-6951a40d/herdr-5799-dataset counts={'checklist_rows': 15, 'fact_rows': 1, 'fact_rows_5799': 1}
~~~

Exit codes: 0 PASS, 1 validation FAIL, 2 missing/unreadable, 3 manifest drift on --verify.

## SHA-256 manifest verification commands

Offline only; run from the folder containing the exact files to publish:

~~~sh
python3 publish_check.py --csv dataset.csv --readme README.md --out manifest.json
python3 publish_check.py --verify manifest.json --csv dataset.csv --readme README.md
# Independent hash cross-check (no network):
sha256sum dataset.csv README.md
python3 -c "import hashlib,pathlib; [print(hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest(), p) for p in ('dataset.csv','README.md')]"
~~~

Compare the SHA-256 values printed by `sha256sum` / the Python one-liner to the `sha256` fields in `manifest.json` for `dataset.csv` and `README.md`; they must match exactly. Re-run `--verify` after any copy or edit — exit 3 means drift.

## Verifying this PUBLISH.md (offline)

~~~sh
python3 check_publish_md.py --md PUBLISH.md
python3 self_test.py
~~~

`check_publish_md.py` checks this file lists the required items: target repo/URL, as-is wording, 15 rows steps 1-15, 5799 FACT row, FACT/DERIVED/UNKNOWN labels, http(s) sources, SHA-256 manifest verification, validator/checklist commands, and the untested/unverified marking.

## Untested / unverified

- Untested/unverified: whether https://huggingface.co/datasets/hivepunk-864-6951a40d/herdr-5799-dataset is live, Hugging Face rendering, and upstream herdr issue 5799 contents. No network call is made here to confirm them.
- The validator/checker are rule-based on whatever CSV/README are supplied; the original capped-folder dataset contents were not present in this isolated self-test.

Left for owner: supply the original as-is files, pass the offline checks above, run the HivemindOS publish step, then verify the public URL against the manifest hashes.
