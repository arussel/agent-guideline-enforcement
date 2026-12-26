#!/usr/bin/env python3
"""endpoints.py  ->  lists the NEW endpoints of every run under its blind id, so I can score r2p, r4 and r5.
Reads blind/KEY.json to find each spec, but never prints the run or the arm."""
import json, os, yaml
exp = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load = lambda *p: yaml.safe_load(open(os.path.join(exp, *p)))
METHODS = ("get", "post", "put", "patch", "delete")
base = load("baseline", "openapi.yaml")["paths"]

def lists(spec, op):
    """Names of the arrays at the top level of the success response."""
    found = []
    for code, resp in op.get("responses", {}).items():
        for media in resp.get("content", {}).values() if str(code).startswith("2") else []:
            s = media.get("schema", {})
            if "$ref" in s:
                s = spec["components"]["schemas"][s["$ref"].split("/")[-1]]
            if s.get("type") == "array":
                found.append("(whole body)")
            found += [k for k, v in s.get("properties", {}).items() if v.get("type") == "array"]
    return ", ".join(found) or "none"

key = json.load(open(os.path.join(exp, "blind", "KEY.json")))
for bid, run in sorted(key.items()):
    spec = load("results", run, "openapi.yaml")
    print(f"\n{bid}")
    for path, item in spec["paths"].items():
        for m in METHODS:
            if m in item and m not in base.get(path, {}):
                params = item.get("parameters", []) + item[m].get("parameters", [])
                query = ", ".join(p["name"] for p in params if p.get("in") == "query") or "none"
                print(f"  {m.upper():6} {path}" + (f"   lists: {lists(spec, item[m])}   query: {query}" if m == "get" else ""))