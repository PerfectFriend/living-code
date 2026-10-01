#!/usr/bin/env python3
"""Структура графа знаний и WIKI для прохода 14."""
import json

p = "/home/thomas/LivingCode/knowledge-base/knowledge-graph.json"
d = json.load(open(p, encoding="utf-8"))
print("top keys:", list(d.keys()) if isinstance(d, dict) else type(d))
if isinstance(d, dict):
    for k, v in d.items():
        if isinstance(v, list):
            print(f"  {k}: list[{len(v)}] sample={json.dumps(v[0], ensure_ascii=False)[:300] if v else None}")
        elif isinstance(v, dict):
            print(f"  {k}: dict keys={list(v.keys())[:12]}")
        else:
            print(f"  {k}: {str(v)[:200]}")
print()
w = open("/home/thomas/LivingCode/knowledge-base/WIKI.md", encoding="utf-8").read()
print("WIKI lines:", len(w.splitlines()), "chars:", len(w))
print("=== WIKI head 40 ===")
print("\n".join(w.splitlines()[:40]))
print("=== WIKI pass8 section ===")
lines = w.splitlines()
idx = [i for i, l in enumerate(lines) if "проход 13" in l or "pass8" in l.lower()]
print("matches:", idx[:10])
for i in idx[:3]:
    print("\n".join(lines[max(0, i - 5):i + 12]))
