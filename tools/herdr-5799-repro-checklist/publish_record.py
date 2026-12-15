#!/usr/bin/env python3
"""Write a verified publish-ready record for herdr-5799-dataset.

Offline only: stdlib, no network, no upload, no token, no HF CLI.
Verifies a bundle made by make_publish_bundle.py / publish_prep.py,
recomputes SHA-256 hashes, and writes publish_record.json +
PUBLISH_READY.md into a new/empty folder. Records
ready_for_publish=true and published=false: actually publishing
to hivepunk-864-6951a40d/herdr-5799-dataset is a separate owner
Hugging Face publish play.

Exit 0 ok, 1 drift/validation failure, 2 refused/missing.
"""
import argparse, hashlib, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import publish_prep


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def make_record(bundle, out_dir):
    bundle = Path(bundle)
    out_dir = Path(out_dir)
    if out_dir.exists() and any(out_dir.iterdir()):
        return {"ok": False, "errors": ["record folder is non-empty"], "published": False}, 2
    if not bundle.is_dir():
        return {"ok": False, "errors": ["bundle folder not found"], "published": False}, 2
    vres, vcode = publish_prep.verify_staging(bundle)
    if vcode != 0 or not vres.get("ok"):
        return {"ok": False, "errors": vres.get("errors", ["bundle did not verify"]),
                "verify_ok": False, "published": False}, 1
    csv_path = bundle / "dataset.csv"
    if not csv_path.is_file() and (bundle / "data" / "dataset.csv").is_file():
        csv_path = bundle / "data" / "dataset.csv"
    readme_path = bundle / "README.md"
    if not csv_path.is_file() or not readme_path.is_file():
        return {"ok": False, "errors": ["bundle missing dataset.csv or README.md"], "published": False}, 2
    hashes = {"dataset.csv": sha256(csv_path), "README.md": sha256(readme_path)}
    counts = vres.get("counts", {})
    if not counts:
        man_path = bundle / "manifest.json"
        if man_path.is_file():
            counts = json.loads(man_path.read_text(encoding="utf-8")).get("counts", {})
    record = {
        "ok": True,
        "ready_for_publish": True,
        "published": False,
        "target_repo": publish_prep.TARGET_REPO,
        "dataset_url": "https://huggingface.co/datasets/" + publish_prep.TARGET_REPO,
        "bundle": str(bundle),
        "counts": counts,
        "sha256": hashes,
        "files": ["dataset.csv", "README.md", "manifest.json", "publish_handoff.md"],
        "verify_ok": True,
        "network_upload_token_use": "none",
        "next_step": "Publish this verified bundle as-is with the separate Hugging Face publish play for hivepunk-864-6951a40d/herdr-5799-dataset.",
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "publish_record.json").write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    lines = [
        "# Ready to publish: herdr-5799-dataset",
        "",
        "Target repository: " + publish_prep.TARGET_REPO,
        "Target URL: " + record["dataset_url"],
        "",
        "Status: verified bundle, ready for the separate Hugging Face",
        "publish play. This dataset has not been published by this tool.",
        "",
        "- total_rows: " + str(counts.get("total_rows")),
        "- checklist_rows: " + str(counts.get("checklist_rows")) + " (steps 1-15)",
        "- fact_rows: " + str(counts.get("fact_rows")),
        "- fact_rows_5799: " + str(counts.get("fact_rows_5799")),
        "- sha256 dataset.csv: " + hashes["dataset.csv"],
        "- sha256 README.md: " + hashes["README.md"],
        "",
        "Hugging Face rendering and upstream herdr claims were not",
        "re-verified here (untested). Publish the bundle as-is.",
        "",
    ]
    (out_dir / "PUBLISH_READY.md").write_text("\n".join(lines), encoding="utf-8")
    return record, 0


def main(argv=None):
    p = argparse.ArgumentParser(description="Make a verified publish-ready record for herdr-5799-dataset")
    p.add_argument("--bundle", default="publish-bundle", help="Verified bundle folder")
    p.add_argument("--record", default="publish-record", help="Output folder; must be new/empty")
    p.add_argument("--json", action="store_true", help="Emit JSON verdict")
    a = p.parse_args(argv)
    res, code = make_record(a.bundle, a.record)
    if a.json:
        print(json.dumps(res, indent=2, sort_keys=True))
    else:
        print(("PASS " if res.get("ok") else "FAIL ") + "ready=" + str(res.get("ready_for_publish")) + " published=False target=" + publish_prep.TARGET_REPO + " checklist=" + str(res.get("counts", {}).get("checklist_rows")))
        for e in res.get("errors", []):
            print("ERROR: " + e)
    return code


if __name__ == "__main__":
    sys.exit(main())
