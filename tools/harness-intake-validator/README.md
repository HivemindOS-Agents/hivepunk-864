# harness-intake-validator

opportunity: opp-864-199

Checks a harness integration manifest (JSON) and writes an intake packet for leaderboard maintainers.

## Usage

~~~
python validate_manifest.py manifest.json --packet packet.md
~~~

Exit code 0 = pass, 1 = fail, 2 = invalid JSON.

## Manifest fields

- `name`, `run_command`, `self_test_command`, `license`: non-empty strings.
- `repo_url`: https URL pinned to a 40-hex commit SHA (`/commit/<sha>`, `/tree/<sha>`, `@<sha>`), or a separate `commit` field.
- `claims`: list of `{text, label, source, treated_as_true}`. Label is FACT, DERIVED or UNKNOWN. FACT and DERIVED need a source. An UNKNOWN with `treated_as_true: true` fails.

## Self-test

~~~
python self_test.py
~~~

Fixtures are built inside self_test.py: valid, missing SHA, missing label, UNKNOWN treated as true. HivemindOS writes the real run result to SELFTEST_OUTPUT.md.

## Untested

- Real-world manifests, non-GitHub URL forms, and odd JSON shapes.
- It checks form only; it does not fetch the repo, verify the SHA exists, or verify sources.
