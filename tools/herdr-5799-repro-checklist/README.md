# herdr-5799-repro-checklist

Dataset tool for herdr issue #5799 ("Copilot sidebar shows idle during
work"). The generator writes one CSV row per repro-checklist item, with
the issue facts repeated on every row so each row stands alone.

## Files

- `make_dataset.py` — generator (offline, standard library only).
- `data/herdr_5799_repro_checklist.csv` — generated dataset: verified
  issue facts plus 15 checklist items R-01..R-15, all status `missing`.
- `self_test.py` — offline self-test; run from inside this folder.
- `ARTIFACTS.md`, `GOAL.md` — earlier folder notes.

## Use

~~~
python3 make_dataset.py
python3 make_dataset.py data/herdr_5799_repro_checklist.csv
python3 self_test.py
~~~

With no argument `make_dataset.py` writes and prints
`data/herdr_5799_repro_checklist.csv`. With an argument it writes to
that path and prints the CSV. `self_test.py` runs the generator and the
CLI on synthetic temp files only, needs no network and no files from
outside this folder, and exits 0 with `--- 0 failure(s) ---` only when
every check passes.

## Columns

issue_number, title, state, url, repo_owner_note, author, labels,
comments, comments_verified, created_at, updated_at, source,
verified_on, repro_id, category, checklist_item, status

Categories: Environment (R-01..R-04), Work in progress (R-05..R-07),
Evidence (R-08..R-10), Reproduction attempt (R-11..R-14), Close-out
(R-15).

## Live-verified fields (source and date)

Verified on 2026-12-04 from GitHub search snippets; primary source
URL: https://github.com/herdrdev/herdr/issues/5799

| field | value | where seen |
| --- | --- | --- |
| issue_number | 5799 | issue URL / page title |
| title | Copilot sidebar shows idle during work | issue page title |
| state | open | issue page |
| author | KevInTheCloud5617 | labels-listing snippet |
| labels | agent-detection; bug; p2; triaged; windows | issue page and labels listing |
| created_at | 2026-11-04 | issue page and labels listing |
| comments | 1 | labels-listing snippet only — recheck |
| url / source | https://github.com/herdrdev/herdr/issues/5799 | issue page URL |

Not verified, and marked as such in the data:

- `repo_owner_note` = "UNKNOWN which is canonical: snippets show
  herdrdev/herdr and ogulcancelik/herdr". The same issue number appears
  under both owner names in the snippets; which is canonical is UNKNOWN.
- `comments_verified` = "seen in one snippet only; recheck".
- `updated_at` = "UNKNOWN" (no updated date was found).
- Comment text and issue body were not read; no claim is made about them.

## Untested

- Runner evidence, not a run by me. I cannot run Python from where this
  is written, so I did not run `self_test.py` this step and wrote no
  `SELFTEST_OUTPUT.md`. HivemindOS writes that file after its runner
  runs the self-test in this folder. The runner result supplied for
  this folder shows state passed on 2026-12-04 11:07 UTC, run
  47322173929, ending `--- 0 failure(s) ---`, including
  `PASS committed data CSV matches generator output`. An earlier runner
  run (2026-12-04 04:54 UTC, run 47269867630) had failed on that check;
  the CSV was regenerated then and this passing result is the first
  runner confirmation of the regenerated file.
- The issue fields come from search snippets, not from reading the live
  issue page; comment count in particular may have changed.
- Superseded earlier drafts in this folder, `issue_5799.csv`,
  `repro_items.json` and `repro_checklist.md`, contain unverified values
  (for example a comment count of 9 and the ogulcan/herdr URL). They are
  kept for history only; the generator and the data CSV are the current
  source of record.
- No Hugging Face publish has been made from this step.
