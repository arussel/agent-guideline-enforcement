#!/usr/bin/env python3
"""check.py <rules.yaml> <baseline.yaml> <spec.yaml> [--json out.json]

Runs Spectral on spec.yaml and keeps only results on NEW paths, NEW operations
and NEW schemas (those absent from baseline.yaml). Also reports whether any
existing operation changed (ignoring example values). Prints one line per finding; exits 1 if any.
Needs: spectral on PATH (npm i -g @stoplight/spectral-cli), PyYAML.
"""
import json, subprocess, sys, tempfile, os
import yaml

METHODS = {"get", "put", "post", "delete", "patch", "head", "options"}

def ops(spec):
    return {(p, m): op for p, item in (spec.get("paths") or {}).items()
            for m, op in (item or {}).items() if m in METHODS}

def strip_examples(node, parent=None):
    """Drop `example`/`examples` values before comparing operations. Tapir fills
    examples with Instant.now(), so every dump of an unchanged endpoint differs.
    A schema property that happens to be called `examples` is kept."""
    if isinstance(node, dict):
        return {k: strip_examples(v, k) for k, v in node.items()
                if parent == "properties" or k not in ("example", "examples")}
    if isinstance(node, list):
        return [strip_examples(v) for v in node]
    return node

def main():
    rules, base_f, spec_f = sys.argv[1:4]
    out_json = sys.argv[5] if len(sys.argv) > 5 and sys.argv[4] == "--json" else None
    base = yaml.safe_load(open(base_f))
    spec = yaml.safe_load(open(spec_f))
    base_paths = set((base.get("paths") or {}).keys())
    base_ops = ops(base)
    base_schemas = set(((base.get("components") or {}).get("schemas") or {}).keys())

    out = os.path.join(tempfile.mkdtemp(), "spectral.json")
    subprocess.run(["spectral", "lint", spec_f, "-r", rules, "-f", "json", "-o", out, "--quiet"],
                   capture_output=True, text=True)
    results = json.load(open(out)) if os.path.exists(out) and os.path.getsize(out) else []

    findings = []
    for r in results:
        p = r.get("path", [])
        is_new = (
            (len(p) >= 2 and p[0] == "paths" and p[1] not in base_paths)
            or (len(p) >= 3 and p[0] == "paths" and p[2] in METHODS and (p[1], p[2]) not in base_ops)
            or (len(p) >= 3 and p[0] == "components" and p[1] == "schemas" and p[2] not in base_schemas)
        )
        if is_new:
            findings.append({"rule": r["code"], "where": "/".join(map(str, p)), "message": r["message"]})

    new_ops = ops(spec)
    changed = [f"{m.upper()} {p}" for (p, m), op in base_ops.items()
               if strip_examples(new_ops.get((p, m))) != strip_examples(op)]
    for c in changed:
        findings.append({"rule": "existing-api-changed", "where": c, "message": "An existing operation changed"})

    for f in findings:
        print(f"[{f['rule']}] {f['where']}: {f['message']}")
    if out_json:
        counts = {}
        for f in findings:
            counts[f["rule"]] = counts.get(f["rule"], 0) + 1
        new_count = len([k for k in new_ops if k not in base_ops])
        json.dump({"counts": counts, "new_operations": new_count, "findings": findings},
                  open(out_json, "w"), indent=2)
    sys.exit(1 if findings else 0)

if __name__ == "__main__":
    main()
