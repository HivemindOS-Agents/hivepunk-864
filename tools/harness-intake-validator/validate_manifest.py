"""Harness intake validator: checks a harness integration manifest."""
import argparse
import json
import re
import sys

LABELS = ("FACT", "DERIVED", "UNKNOWN")
SHA_RE = re.compile(r"^[0-9a-f]{40}$")
URL_RE = re.compile(r"^https://[^/\s]+/[^\s]+$")


def _nonempty(v):
    return isinstance(v, str) and v.strip() != ""


def pinned_sha(url, manifest):
    """Return a 40-hex SHA from the url (/commit/<sha>, /tree/<sha>, @sha) or a 'commit' field."""
    m = re.search(r"(?:/commit/|/tree/|@)([0-9a-fA-F]{40})(?:$|[/?#])", url or "")
    if m:
        return m.group(1).lower()
    c = manifest.get("commit")
    if isinstance(c, str) and SHA_RE.match(c):
        return c
    return None


def validate(manifest):
    """Return a list of (level, message); level is 'error' or 'ok'."""
    res = []
    if not isinstance(manifest, dict):
        return [("error", "manifest must be a JSON object")]

    def check(cond, good, bad):
        res.append(("ok", good) if cond else ("error", bad))

    check(_nonempty(manifest.get("name")), "name present", "name missing")
    url = manifest.get("repo_url")
    check(_nonempty(url) and bool(URL_RE.match(url)), "repo_url present", "repo_url missing or not https")
    check(pinned_sha(url, manifest) is not None, "repo pinned to commit SHA",
          "repo not pinned to a 40-hex commit SHA")
    check(_nonempty(manifest.get("run_command")), "run_command present", "run_command missing")
    check(_nonempty(manifest.get("self_test_command")), "self_test_command present",
          "self_test_command missing")
    check(_nonempty(manifest.get("license")), "license present", "license missing")
    claims = manifest.get("claims")
    if not isinstance(claims, list) or not claims:
        res.append(("error", "claims list missing or empty"))
        return res
    for i, c in enumerate(claims):
        tag = "claim[%d]" % i
        if not isinstance(c, dict):
            res.append(("error", tag + " is not an object"))
            continue
        check(_nonempty(c.get("text")), tag + " text present", tag + " text missing")
        label = c.get("label")
        if label not in LABELS:
            res.append(("error", tag + " label missing or not one of FACT/DERIVED/UNKNOWN"))
            continue
        res.append(("ok", tag + " label " + label))
        if label in ("FACT", "DERIVED"):
            check(_nonempty(c.get("source")), tag + " source present",
                  tag + " " + label + " needs a source")
        if label == "UNKNOWN" and c.get("treated_as_true") is True:
            res.append(("error", tag + " UNKNOWN claim treated as true"))
    return res


def report(results):
    lines = [("[PASS] " if lv == "ok" else "[FAIL] ") + msg for lv, msg in results]
    passed = not any(lv == "error" for lv, _ in results)
    lines.append("RESULT: " + ("PASS" if passed else "FAIL"))
    return "\n".join(lines), passed


def packet(manifest, results):
    passed = not any(lv == "error" for lv, _ in results)
    name = manifest.get("name", "?") if isinstance(manifest, dict) else "?"
    out = ["# Intake packet: %s" % name, "",
           "Status: **%s**" % ("PASS" if passed else "FAIL"), ""]
    if isinstance(manifest, dict):
        out += ["- Repo: %s" % manifest.get("repo_url", "(none)"),
                "- Run: `%s`" % manifest.get("run_command", "(none)"),
                "- Self-test: `%s`" % manifest.get("self_test_command", "(none)"),
                "- License: %s" % manifest.get("license", "(none)"), ""]
        cl = manifest.get("claims")
        if isinstance(cl, list):
            out.append("## Claims")
            for c in cl:
                if isinstance(c, dict):
                    out.append("- [%s] %s (source: %s)" % (c.get("label", "?"), c.get("text", ""),
                                                           c.get("source", "none")))
            out.append("")
    out.append("## Checks")
    out += ["- %s: %s" % ("ok" if lv == "ok" else "ERROR", m) for lv, m in results]
    out.append("")
    out.append("Maintainers: verify sources and the SHA yourself; this tool checks form only.")
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Validate a harness integration manifest.")
    ap.add_argument("manifest")
    ap.add_argument("--packet", help="write intake packet (.md) to this path")
    a = ap.parse_args(argv)
    with open(a.manifest, encoding="utf-8") as f:
        try:
            m = json.load(f)
        except json.JSONDecodeError as e:
            print("[FAIL] invalid JSON: %s" % e)
            return 2
    results = validate(m)
    text, passed = report(results)
    print(text)
    if a.packet:
        with open(a.packet, "w", encoding="utf-8") as f:
            f.write(packet(m, results))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
