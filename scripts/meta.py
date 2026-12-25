#!/usr/bin/env python3
"""meta.py <transcript.jsonl>  ->  JSON with cost, turns, duration, tool usage.
Reads Claude Code's `--output-format stream-json --verbose` output."""
import json, sys, collections

tools = collections.Counter()
skills, subagents, result = [], [], {}
for line in open(sys.argv[1]):
    try:
        ev = json.loads(line)
    except ValueError:
        continue
    if ev.get("type") == "assistant":
        for c in (ev.get("message") or {}).get("content") or []:
            if c.get("type") == "tool_use":
                tools[c["name"]] += 1
                inp = c.get("input") or {}
                if c["name"] == "Skill":
                    skills.append(inp.get("skill") or inp.get("command"))
                if c["name"] in ("Agent", "Task"):
                    subagents.append(inp.get("subagent_type"))
    if ev.get("type") == "result":
        result = ev

print(json.dumps({
    "session_id": result.get("session_id"),
    "cost_usd": result.get("total_cost_usd"),
    "num_turns": result.get("num_turns"),
    "duration_ms": result.get("duration_ms"),
    "usage": result.get("usage"),
    "is_error": result.get("is_error"),
    "skills_used": skills,
    "subagents_used": subagents,
    "tool_counts": dict(tools),
}, indent=2))
