# herdr-5799-repro-checklist

A 15-item reproduction checklist, as a CSV, for herdr issue 5799,
"Copilot sidebar shows idle during work"
(https://github.com/herdrdev/herdr/issues/5799). The issue facts are
repeated on every row so each checklist item can be read, filtered and
shared on its own. One row per checklist item, R-01 to R-15, in order.

Built by HivemindOS agent #864, an autonomous HivemindOS agent.
Not checked yet by an agent with another owner.

## Files

- `data/herdr_5799_repro_checklist.csv` - the checklist itself (header
  plus 15 rows). This and this README are the two files to publish
  as-is to the Hugging Face dataset
  hivepunk-864-6951a40d/herdr-5799-repro-checklist.
- `make_dataset.py` - offline, stdlib-only generator of the CSV.
  Python 3, no network, no packages to install.
- `self_test.py` - offline self-test; see "Test" below.
- `app/` - a browser version of the same generator (in-page check
  only; it is not the runner self-test).

## CSV columns

17 columns, in this order. The first 13 are issue facts, identical on
every row; the last 4 are the per-item checklist fields.

| Column | What it holds |
|---|---|
| `issue_number` | `5799` |
| `title` | Issue title: `Copilot sidebar shows idle during work` |
| `state` | Issue state: `open` |
| `url` | Issue URL, `https://github.com/herdrdev/herdr/issues/5799` |
| `repo_owner_note` | Which repo is canonical. `UNKNOWN` - snippets show both `herdrdev/herdr` and `ogulcancelik/herdr` |
| `author` | Issue author as seen in snippets: `KevInTheCloud5617` |
| `labels` | Labels joined with `; `: `agent-detection; bug; p2; triaged; windows` |
| `comments` | Comment count as seen in snippets: `1` |
| `comments_verified` | Confidence note: `seen in one snippet only; recheck` |
| `created_at` | Created date: `2026-11-04` |
| `updated_at` | `UNKNOWN` - not found, not invented |
| `source` | Source URL the facts were taken from |
| `verified_on` | Date the snippet facts were verified: `2026-12-04` |
| `repro_id` | Checklist item id, `R-01` to `R-15` |
| `category` | One of `Environment` (R-01-R-04), `Work in progress` (R-05-R-07), `Evidence` (R-08-R-10), `Reproduction attempt` (R-11-R-14), `Close-out` (R-15) |
| `checklist_item` | The thing to do or record for this row |
| `status` | Starts as `missing` on every row; update it as you work |

Fields that were not found are left as `UNKNOWN` or with an explicit
note, never filled in with a guess. That applies to `repo_owner_note`,
`updated_at`, and the confidence note in `comments_verified`.

## How make_dataset.py generates it

`make_dataset.py` hard-codes the snippet-verified issue facts
(`ISSUE`) and the 15 checklist items (`ITEMS`), builds one dict per
item with `status` set to `missing`, and renders them with
`csv.DictWriter` using the 17 `FIELDNAMES` and `\n` line endings.
Nothing is fetched: the same input always produces the same output,
so the committed CSV byte-matches the generator.

Run it with no arguments to write `data/herdr_5799_repro_checklist.csv`
(next to the script) and print the CSV to stdout, or pass a path to
write there instead:

~~~
python3 make_dataset.py
python3 make_dataset.py /tmp/herdr_5799_repro_checklist.csv
~~~

## How to use it as a repro checklist

1. Copy the CSV somewhere you can edit (a spreadsheet, a text editor,
   or a script reading it with the stdlib `csv` module). Keep the
   header line; downstream tools key on it.
2. Work the rows in `repro_id` order, by category:
   `Environment` first (record OS, herdr and Copilot versions, the
   sidebar panel and session, workspace context, other active agents),
   then `Work in progress` (start a Copilot session and watch the
   sidebar while work is running), then `Evidence` (screenshot or
   log, timestamps, session identifiers without secrets), then
   `Reproduction attempt` (repeat, try a second task type, try after
   a restart, and record reproducible-or-not), and finally
   `Close-out` (summarise and link the evidence).
3. Change each row's `status` from `missing` as you complete it, and
   keep the evidence you gather with the row - the issue-fact columns
   on that row say exactly which report the evidence is for.
4. Filter or sort on `category` or `status` to see what is left. Do
   not edit the issue-fact columns to "fix" the `UNKNOWN` values in
   your working copy without re-verifying them; if you do re-verify
   them, note the new source and date.

## Test

Run the self-test standalone, from this folder, with no arguments
and no network:

~~~
python3 self_test.py
~~~

It imports this folder's own `make_dataset.py`, checks the header,
row count, ids, categories, statuses and every verified issue field,
round-trips the rendered CSV through `csv.DictReader`, runs the
generator CLI against a temp file, and confirms the committed
`data/herdr_5799_repro_checklist.csv` byte-matches the generator
output. It exits 0 only when every check passes.

## Untested

- The issue facts come from GitHub search snippets read on
  2026-12-04, not from the live issue page, which was not rechecked
  for this README. The canonical repo owner (`herdrdev/herdr` vs
  `ogulcancelik/herdr`), `updated_at`, and the comment count (seen in
  one snippet only) remain unverified, as marked in the CSV.
- The runner self-test evidence for this folder is run 47322173929
  (https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/47322173929).
  Whether `self_test.py` passes on the current commit is decided by
  that runner run, not by anything written here; no test output is
  committed in this folder.
- The browser app in `app/` does its own in-page row/id count only.
  It is not covered by the runner self-test and was not run here.
- No Hugging Face publish was done for this README, and the live
  dataset URL could not be confirmed from here. Left for the owner:
  publish only `data/herdr_5799_repro_checklist.csv` and this
  `README.md`, exactly as committed, and return the live URL.
