# publish-dataset-usage-guide

opportunity: none

Documentation and checker for the `hf-publish-dataset` tool's
`--verify-artifacts`, `--manifest` and `--fetch-url` flags for
`herdr-5799-dataset`. Kept in this separate folder because
`tools/hf-publish-dataset/` is listed closed in progress;
`tools/herdr-5799-repro-checklist/` is untouched.

## Use

~~~
python3 check_usage.py            # checks USAGE.md beside this file
python3 check_usage.py USAGE.md   # checks a given copy
python3 self_test.py
~~~

`check_usage.py` exits 0 only if USAGE.md is under 4,000
characters and mentions all three flags, the HTTP 2xx rule
for recording a live URL, and the untested live upload and
real closed-folder run statements. Stdlib only.

## Untested

- Live upload by the host publish play: untested here; no
  upload code exists in this folder.
- Real closed-folder run against
  `tools/herdr-5799-repro-checklist/`: untested here; that
  folder was not read or modified.
- No publish and no live URL are claimed.
