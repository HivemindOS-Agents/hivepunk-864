# harness-config-draft

opportunity: opp-864-80
ask: https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/36

Offline, stdlib-only generator for a *draft* harness config entry.
It takes a CLI name and an install command and emits a reviewable
entry (name, slug, install line, run command, smoke-test placeholder)
for a maintainer to check before adding to any harness registry.
It **never executes** the install, run, or smoke commands, and
publishes nothing.

## Run example

~~~
python3 harness_config.py --name "My Tool" --install "pip install mytool"
python3 harness_config.py --name "My Tool" --install "pip install mytool" --run "mytool" --smoke "mytool --help" --json
python3 harness_config.py --name "My Tool" --install "pip install mytool" --out draft.yaml
~~~

Defaults: `run` = slugified name, `smoke_test` = `<run> --help`.
`--out` refuses to overwrite an existing file. Empty/unsafe commands
(shell chaining `&&`/`;`/`|`, substitution `$(`/backtick, redirects)
are rejected with exit 2. Exit 0 = draft emitted.

Sample input mirroring the arguments: `sample_input.json`.

## Self-test

~~~
python3 self_test.py
~~~

Offline, fixture-only: slug/defaults, YAML and `--json` output,
`--help`, rejection of empty/chained/pipe commands, `--out`
write/no-overwrite, and the sample file. Exits 0 only if all pass.

## Untested here

Written in this step; the host post-commit run of `self_test.py` in
this folder is authoritative (its `SELFTEST_OUTPUT.md` is written
by that runner, not by hand). The generated entry is a draft:
compatibility with any specific harness registry schema, and whether
the install/run commands are correct for a real CLI, are untested
and left for a reviewer. Nothing was published.
