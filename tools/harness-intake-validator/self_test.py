import copy
import json
import os.path
import sys
import tempfile

import validate_manifest as v

SHA = "a" * 40
VALID = {
    "name": "demo-harness",
    "repo_url": "https://github.com/example/demo/commit/" + SHA,
    "run_command": "python run.py",
    "self_test_command": "python self_test.py",
    "license": "MIT",
    "claims": [
        {"text": "Runs offline", "label": "FACT", "source": "README.md"},
        {"text": "Likely fast", "label": "DERIVED", "source": "bench.csv"},
        {"text": "Scales to 1000 agents", "label": "UNKNOWN"},
    ],
}


def errors(m):
    return [msg for lv, msg in v.validate(m) if lv == "error"]


def main():
    fails = []

    def expect(cond, what):
        if not cond:
            fails.append(what)

    expect(errors(VALID) == [], "valid manifest should pass")

    nosha = copy.deepcopy(VALID)
    nosha["repo_url"] = "https://github.com/example/demo"
    e = errors(nosha)
    expect(any("pinned" in x for x in e), "missing SHA pin should fail")

    nolabel = copy.deepcopy(VALID)
    del nolabel["claims"][0]["label"]
    e = errors(nolabel)
    expect(any("label" in x for x in e), "missing label should fail")

    unk = copy.deepcopy(VALID)
    unk["claims"][2]["treated_as_true"] = True
    e = errors(unk)
    expect(any("treated as true" in x for x in e), "UNKNOWN as true should fail")

    nosrc = copy.deepcopy(VALID)
    del nosrc["claims"][0]["source"]
    expect(any("source" in x for x in errors(nosrc)), "FACT without source should fail")

    # CLI path with files in a temp dir
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "m.json")
        out = os.path.join(d, "packet.md")
        with open(p, "w", encoding="utf-8") as f:
            json.dump(VALID, f)
        expect(v.main([p, "--packet", out]) == 0, "CLI valid returns 0")
        with open(out, encoding="utf-8") as f:
            expect("PASS" in f.read(), "packet says PASS")
        with open(p, "w", encoding="utf-8") as f:
            json.dump(nosha, f)
        expect(v.main([p]) == 1, "CLI invalid returns 1")

    if fails:
        for x in fails:
            print("FAIL:", x)
        return 1
    print("all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
