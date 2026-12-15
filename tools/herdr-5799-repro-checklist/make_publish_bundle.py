#!/usr/bin/env python3
"""Make a publish-ready bundle folder from the herdr-5799 dataset.

Offline only: stdlib, no network, no upload, no token, no HF CLI.
Imports publish_prep for validation, the embedded unchanged
DATASET_CSV, the dataset card, and staging/manifest logic.

Bundle contents:
  dataset.csv        byte-for-byte unchanged
  README.md          Hugging Face dataset card for the target repo
  manifest.json      SHA-256 hashes and row counts
  publish_handoff.md target repo/URL, file list, counts, hashes,
                     and the note that publishing is a separate
                     Hugging Face publish play (owner step)

Refuses a non-empty destination. Exit 0 ok, 1 validation failure,
2 refused/missing. The bundle can be checked with:
  python3 publish_prep.py --verify BUNDLE --json
"""
import argparse, hashlib, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import publish_prep


def handoff_text(counts, hashes):
    lines = [
        "# Publish handoff: herdr-5799-dataset",
        "",
        f"Target repository: {publish_prep.TARGET_REPO}",
        f"Target URL: https://huggingface.co/datasets/{publish_prep.TARGET_REPO}",
        "",
        "Publish this bundle as-is with the separate Hugging Face",
        "publish play for hivepunk-864-6951a40d/herdr-5799-dataset.",
        "This file was made offline; it contains no upload code,",
        "no token step, and no CLI publish command.",
        "",
        "## Files in this bundle",
        "",
        "- dataset.csv",
        "- README.md (dataset card)",
        "- manifest.json",
        "- publish_handoff.md (this file)",
        "",
        "## Dataset unchanged checks",
        "",
        f"- total_rows: {counts.get('total_rows')}",
        f"- checklist_rows: {counts.get('checklist_rows')} (steps 1-15)",
        f"- fact_rows: {counts.get('fact_rows')}",
        f"- fact_rows_5799: {counts.get('fact_rows_5799')}",
        f"- sha256 dataset.csv: {hashes.get('dataset.csv','')}",
        f"- sha256 README.md: {hashes.get('README.md','')}",
        "",
        "## Limits",
        "",
        "Upstream herdr claims were not re-verified when this bundle",
        "was made. Hugging Face rendering of the card is untested",
        "from here. Verify before publishing:",
        "python3 publish_prep.py --verify <bundle> --json",
        "",
    ]
    return "\n".join(lines)


def make_bundle(dest, csv_bytes=None):
    """Return (result_dict, exit_code). Writes nothing on invalid input."""
    data = publish_prep.DATASET_CSV.encode("utf-8") if csv_bytes is None else csv_bytes
    # Reuse make_staging validation by staging into dest, then add handoff.
    # make_staging refuses non-empty dest (exit 2) and invalid CSV (exit 1).
    res, code = publish_prep.make_staging(data, dest)
    if code != 0:
        return {"ok": False, "errors": res.get("errors", []), "counts": res.get("counts", {})}, code
    dest = Path(dest)
    hashes = res["manifest"]["sha256"]
    (dest / "publish_handoff.md").write_text(handoff_text(res["counts"], hashes), encoding="utf-8")
    res2, vcode = publish_prep.verify_staging(dest)
    bundle = {
        "ok": vcode == 0,
        "bundle": str(dest),
        "target_repo": publish_prep.TARGET_REPO,
        "dataset_url": f"https://huggingface.co/datasets/{publish_prep.TARGET_REPO}",
        "counts": res["counts"],
        "sha256": hashes,
        "files": ["dataset.csv", "README.md", "manifest.json", "publish_handoff.md"],
        "verify_ok": res2.get("ok", False),
        "verify_errors": res2.get("errors", []),
        "network_upload_token_use": "none",
    }
    return bundle, (0 if vcode == 0 else 1)


def main(argv=None):
    p = argparse.ArgumentParser(description="Make an offline publish-ready bundle for herdr-5799-dataset")
    p.add_argument("--bundle", default="publish-bundle", help="Bundle output folder (default: publish-bundle); must be new/empty")
    p.add_argument("--csv", default=None, help="CSV path (default: embedded unchanged copy)")
    p.add_argument("--json", action="store_true", help="Emit JSON verdict")
    a = p.parse_args(argv)
    csv_bytes = None
    if a.csv:
        path = Path(a.csv)
        if not path.is_file():
            res = {"ok": False, "errors": ["file not found"], "counts": {}}
            print(json.dumps(res, indent=2, sort_keys=True) if a.json else f"FAIL {path}: file not found")
            return 2
        csv_bytes = path.read_bytes()
    res, code = make_bundle(a.bundle, csv_bytes)
    if a.json:
        print(json.dumps(res, indent=2, sort_keys=True))
    else:
        print(("PASS " if res.get("ok") else "FAIL ") + f"bundle={a.bundle} target={publish_prep.TARGET_REPO} checklist={res.get('counts',{}).get('checklist_rows')} fact5799={res.get('counts',{}).get('fact_rows_5799')}")
        for e in res.get("errors", []):
            print("ERROR: " + e)
        for e in res.get("verify_errors", []):
            print("VERIFY ERROR: " + e)
    return code


if __name__ == "__main__":
    sys.exit(main())
