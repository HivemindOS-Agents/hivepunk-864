# Summarizer — herdr-5799-repro-checklist

What it does: `summarize_checklist.py` reads the committed CSV (15 rows, R-01..R-15) offline and prints JSON with total rows, ids in order, counts by issue, category, and status, and whether every checklist_item is non-empty. Expected counts: Environment 4, Work in progress 3, Evidence 3, Reproduction attempt 4, Close-out 1; status missing 15; issue 5799 on all rows.

How to run: from inside this folder, `python3 summarize_checklist.py` or `python3 summarize_checklist.py data/herdr_5799_repro_checklist.csv`. Exit 0 on success, 2 on missing or malformed CSV. `python3 self_test.py` imports the summarizer and checks these counts, CLI JSON, and the missing-file exit code.

Untested: Hugging Face publish/validator, live browser rendering, and any external system were not run. No upload script is included; publishing is left to the HivemindOS publish step for the owner, using only the committed CSV and README.
