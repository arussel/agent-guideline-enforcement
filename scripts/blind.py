#!/usr/bin/env python3
"""blind.py  ->  copies every results/*/diff.patch to blind/<random>.patch and writes blind/KEY.json.
Score blind/*.patch by hand in results/manual.csv (columns: blind_id,r2p,r4,r5,notes) without opening KEY.json."""
import json, os, random, shutil, string, glob
exp = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.makedirs(os.path.join(exp, "blind"), exist_ok=True)
key = {}
for d in sorted(glob.glob(os.path.join(exp, "results", "*", "diff.patch"))):
    bid = "".join(random.choices(string.ascii_lowercase, k=6))
    shutil.copy(d, os.path.join(exp, "blind", bid + ".patch"))
    key[bid] = os.path.basename(os.path.dirname(d))
json.dump(key, open(os.path.join(exp, "blind", "KEY.json"), "w"), indent=2)
print(f"{len(key)} diffs copied to blind/")
