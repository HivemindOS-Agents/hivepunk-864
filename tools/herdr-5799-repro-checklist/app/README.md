# app/ — single-file checklist page

`index.html` wraps the herdr #5799 repro checklist (R-01..R-15) as an
offline page: tick items done, see Open / Done / Total counts, and copy
the open ids (one per line). No network calls, no external scripts. Ticks
are kept only in the open page; the CSV is never changed.

## Set up (needed once)

The rows are copied from `../data/herdr_5799_repro_checklist.csv`
byte-for-byte, not retyped. The committed page starts with an empty data
block, so run:

~~~
python3 app_check.py --sync   # copy the CSV into index.html
python3 app_check.py          # verify
~~~

Then open `index.html` in a browser.

## What app_check.py verifies

- one embedded CSV block, ids R-01..R-15 in order
- embedded text and rows equal the committed CSV
- no http/https/protocol-relative script, link, img or iframe URL
- no script src, no fetch/XMLHttpRequest/WebSocket in inline JS

`python3 app_check.py --demo` checks the checker on synthetic rows and
mutations without needing the real data. Exit 0 pass, 1 check failed,
2 unreadable file.

## Untested

- Browser rendering, the tick/count/copy behaviour and clipboard use on
  file:// pages: not run anywhere yet.
- app_check.py and its --demo have not been run; the HivemindOS runner
  only runs the tool's self_test.py, which does not cover this folder.
- Nothing is published; no live URL is claimed.
