#!/usr/bin/env python3
"""summary.py  ->  prints one row per arm: mean violations per rule, compile/test pass rate, mean cost.
Joins results/*/lint.json, meta.json and (if present) results/manual.csv via blind/KEY.json."""
import csv, glob, json, os, statistics as st, collections
exp = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
key = json.load(open(os.path.join(exp, "blind", "KEY.json"))) if os.path.exists(os.path.join(exp, "blind", "KEY.json")) else {}
manual = {}
mpath = os.path.join(exp, "results", "manual.csv")
if os.path.exists(mpath):
    for row in csv.DictReader(open(mpath)):
        manual[key.get(row["blind_id"], row["blind_id"])] = row
rows = collections.defaultdict(list)
for d in sorted(glob.glob(os.path.join(exp, "results", "*__*__r*"))):
    rid = os.path.basename(d); arm = rid.split("__")[0]
    read = lambda f: open(os.path.join(d, f)).read().strip() if os.path.exists(os.path.join(d, f)) else ""
    lint = json.load(open(os.path.join(d, "lint.json"))) if os.path.exists(os.path.join(d, "lint.json")) else {"counts": {}}
    meta = json.load(open(os.path.join(d, "meta.json"))) if os.path.exists(os.path.join(d, "meta.json")) else {}
    c = lint["counts"]; m = manual.get(rid, {})
    rows[arm].append({
        "r1": c.get("r1-snake-case-properties", 0), "r2": c.get("r2-kebab-case-paths", 0),
        "r3": c.get("r3-problem-json", 0), "changed": c.get("existing-api-changed", 0),
        "r2p": float(m["r2p"]) if m.get("r2p") else None,
        "r4": float(m["r4"]) if m.get("r4") else None, "r5": float(m["r5"]) if m.get("r5") else None,
        "compiles": read("compiles") == "ok", "tests": read("tests") == "pass",
        "cost": meta.get("cost_usd") or 0, "skill": bool(meta.get("skills_used")),
    })
cols = ["r1", "r2", "r2p", "r3", "r4", "r5", "changed"]
print("arm          n  " + "  ".join(f"{c:>7}" for c in cols) + "  compile  tests  cost$  skill")
for arm, rs in sorted(rows.items()):
    def mean(k):
        v = [r[k] for r in rs if r[k] is not None]
        return f"{st.mean(v):7.2f}" if v else "      -"
    pct = lambda k: f"{100 * sum(r[k] for r in rs) / len(rs):5.0f}%"
    print(f"{arm:12} {len(rs):2}  " + "  ".join(mean(c) for c in cols)
          + f"  {pct('compiles')}  {pct('tests')}  {st.mean(r['cost'] for r in rs):5.2f}  {pct('skill')}")
