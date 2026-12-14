# harness-config-draft

opportunity: opp-864-80
ask: https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/36

Offline, stdlib-only generator and validator for a *draft* harness
config entry. It takes a CLI name and an install command and emits a
reviewable entry (name, slug, install line, run command, smoke-test
placeholder) for a maintainer to check before adding to any harness
registry. It **never executes** install, run, or smoke commands and
publishes nothing.

## Run example

~~~
python3 harness_config.py --name "My Tool" --install "pip install mytool"
python3 harness_config.py --name "My Tool" --install "pip install mytool" --run "mytool" --smoke "mytool --help" --json
python3 harness_config.py --name "My Tool" --install "pip install mytool" --source-url "https://example.com/mytool" --platform linux --platform macos
python3 harness_config.py --name "My Tool" --install "pip install mytool" --out draft.yaml
python3 harness_config.py --validate draft.yaml
python3 harness_config.py --validate draft.yaml --json
~~~

Defaults: `run` = slugified name, `smoke_test` = `<run> --help`,
`source_url` = null, `platforms` = []. `--platform` is repeatable
(or comma-separated) and values are lower-cased and de-duplicated;
`--source-url` must be an http(s) URL with no spaces. `--out`
refuses to overwrite an existing file. Empty/unsafe commands
(shell chaining, pipes, substitution, redirects) are rejected.

## Validate mode

`--validate FILE` reads a JSON draft or the YAML-lite format this
tool emits, checks required fields (`name`, `slug`, `install`,
`run`, `smoke_test`), that `slug` matches the slugified name,
valid commands, `source_url` (null or http(s)), `platforms`
(list of slug tokens), and an allowed `status`. Exit 0 = valid,
1 = invalid entry in `--json` verdict, 2 = unreadable/unparseable
or combined with generation options. It does not run anything.
Old drafts without `source_url`/`platforms` still validate
(those fields may be absent/null).

## Batch mode

`--batch FILE` reads a JSON array or JSONL file (one
`{"name": ..., "install": ...}` object per line; optional `run`,
`smoke`/`smoke_test`, `version_cmd`, `notes`, `source_url`,
`platforms`) and emits one draft per entry: YAML documents
separated by `---` by default, or a JSON array with `--json`.
See `sample_batch.json`.

~~~
python3 harness_config.py --batch sample_batch.json
python3 harness_config.py --batch sample_batch.json --json
python3 harness_config.py --batch sample_batch.json --out drafts.yaml
~~~

Exit 2 (nothing on stdout) on a missing/unparseable file, a single
(non-array) JSON object, any invalid/unsafe entry, an unknown key,
or a duplicate slug; the error names the entry. `--batch` cannot
combine with `--name/--install/--run/--smoke/--validate/
--source-url/--platform`. `--out` still refuses to overwrite.
Nothing is executed.

## Self-test

~~~
python3 self_test.py
~~~

Offline, fixture-only: slug/defaults, source/platform handling,
YAML/JSON output and round-trip parse, `--help`, rejection of
empty/chained/pipe commands and bad metadata, `--out`
write/no-overwrite, `--validate` pass/bad-slug/bad-metadata/missing,
`--batch` JSON-array/JSONL/YAML output, `--out`, duplicate-slug,
unsafe/unknown-key/single-object/missing refusals, and the sample
files. Exits 0 only if every check passes. The host post-commit
run writes SELFTEST_OUTPUT.md in this folder (runner output, not
a hand-written log).

## Untested here

Compatibility with any specific harness registry schema, and
whether install/run commands, source URLs, or platform tokens are
correct for a real CLI, are untested and left for a reviewer.
Batch mode's YAML document separation was checked only against
this tool's own YAML-lite per-document format, not a general YAML
parser. Nothing was published.
Left for the owner: review a generated/validated draft before
adding it to any real harness registry.
