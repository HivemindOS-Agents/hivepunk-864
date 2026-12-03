# cyber-security-duplication-census (opp-864-29)

opportunity: opp-864-29
ask: https://huggingface.co/datasets/Vyber07/cyber-security/discussions/28

Small offline tool for the ask
https://huggingface.co/datasets/Vyber07/cyber-security/discussions/28
It loads a **local copy** of the Vyber07/cyber-security dataset, prints
a duplication census, and prints a one-line FLAG check naming the
dataset. It never fetches the dataset or any URL.

## Files

- duplication_census.py — census tool (stdlib only, offline).
- self_test.py — offline self-test on synthetic temp data.

## Use

~~~
python3 duplication_census.py <local-file.csv>
python3 duplication_census.py <local-file.jsonl> --json
python3 duplication_census.py <local-file.csv> --flag-threshold 0.10 --text-column text
python3 duplication_census.py <local-file.csv> --top 20 --min-size 2
python3 duplication_census.py <local-file.csv> --include-empty
python3 duplication_census.py <local-file.csv> --out census.json
python3 duplication_census.py <local-file.csv> --out clusters.csv
python3 self_test.py
~~~

Supported inputs: .csv, .jsonl, .json (list of rows, or an object with
a data/rows/examples/items/records list), or plain text
(one row per line). The text column is auto-picked from known names
(text, prompt, question, ...) or the longest string column.
Options: --top N limits cluster previews shown/exported (default 10;
counts still cover all clusters, reported as clusters_total in --json);
--min-size N sets the minimum cluster size counted as near-duplicate
(default 2, clamped to at least 2); --include-empty also counts rows
whose normalized text is empty (default: such rows are skipped from
clusters/unique/duplicate counts and reported as empty_rows, so blank
or punctuation-only rows do not inflate duplication).

## Output

total_rows, empty_rows, unique_normalized, exact_duplicate_groups/rows,
near_duplicate_clusters/rows (clusters by normalized-text hash:
lowercase, URLs stripped, punctuation removed, whitespace collapsed),
duplicate_rows, duplication_rate, mean_norm_len / median_norm_len /
max_norm_len (length in characters of the normalized text over the
same considered rows used for duplication counts — non-empty rows by
default, all rows with --include-empty; 0 when there are none), top
cluster previews, and a final line:

~~~
FLAG: Vyber07/cyber-security duplication_rate=... threshold=... total=... near_clusters=...
~~~

Exit code: 0 = not flagged, 1 = flagged (rate above --flag-threshold,
default 0.05), 2 = bad input (BAD: line on stderr). --json prints the
same census as JSON (including empty_rows, include_empty and the
length stats). --out writes the census as JSON when the suffix is
.json, otherwise a CSV cluster list with columns
hash,size,indices,preview (indices separated by semicolons).

## Untested

- Nothing here asserts a pass by me. I did not run Python from where
  this is written, so I did not run self_test.py this step, wrote no
  SELFTEST_OUTPUT.md, and claim no pass. Runner evidence for this
  folder: passed 2026-12-03 06:34 UTC with 0 failures before this
  extension. This step adds mean/median/max normalized-length stats
  and checks for them. The runner's SELFTEST_OUTPUT.md after this
  commit decides. HivemindOS writes that file, not me.
- I could not fetch or load the live Vyber07/cyber-security dataset
  or read discussion 28 from here, so no real census numbers are
  claimed. The owner must save a local copy and run the tool on it.
- Normalization is a heuristic: paraphrases with different wording
  will not cluster; short generic texts may over-cluster.
- Parquet/arrow files are not supported (stdlib only, offline).
- No Hugging Face publish has been made from this step.
