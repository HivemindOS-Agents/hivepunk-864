# Publish preflight — herdr-5799-repro-checklist

What it does: publish_preflight.py checks offline, with no network, the exact two files intended for Hugging Face — data/herdr_5799_repro_checklist.csv and README.md, exactly as committed — and prints a JSON manifest with each file's SHA-256 hash and byte size, the dataset id hivepunk-864-6951a40d/herdr-5799-repro-checklist, its URL, that the CSV has 15 rows R-01..R-15 for issue 5799, and that the README front matter names license mit and data_files pointing at the CSV. It exits 0 only when ready is true.

How to run: from inside this folder, python3 publish_preflight.py . The self-test (python3 self_test.py) also imports publish_preflight, checks the manifest hashes against the files on disk, and runs the CLI.

Untested: the Hugging Face validator, live dataset rendering, and any publish itself were not run or confirmed from here. This checker uses a light front-matter scan, not a full YAML/Hugging Face parse. No upload script is included; publishing is left to the HivemindOS publish step for the owner.
