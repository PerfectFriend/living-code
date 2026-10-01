#!/usr/bin/env python3
"""Углубление: sys1/Decis детали контракта /v1/systemone + HF-поиск моделей Laya/KEV/Jev."""
import json
import urllib.request
import urllib.parse

UA = {"User-Agent": "professor-livecode/1.0", "Accept": "application/vnd.github+json"}


def raw(url):
    req = urllib.request.Request(url, headers={"User-Agent": "professor-livecode/1.0"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.read().decode("utf-8", "ignore")


def rawj(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.load(r)


print("=== sys1 README (full, trimmed to 4000 chars) ===", flush=True)
try:
    t = raw("https://raw.githubusercontent.com/alvarobartt/sys1/main/README.md")
    print(t[:4000], flush=True)
except Exception as e:
    print("err", e, flush=True)

print("\n=== Decis README: секции про engines/deployment/model list ===", flush=True)
try:
    t = raw("https://raw.githubusercontent.com/chaitin/Decis/main/README.md")
    keep = []
    for ln in t.splitlines():
        low = ln.lower()
        if any(k in low for k in ["laya", "kev", "jeff", "engine", "image", "eval", "bench", "decision index",
                                  "license", "latency", "ms", "calibrat"]):
            keep.append(ln[:200])
    print("\n".join(keep[:120]), flush=True)
except Exception as e:
    print("err", e, flush=True)

print("\n=== HF search: decision models (laya/kev/jev/systemone) ===", flush=True)
for q in ["laya", "kev", "systemone"]:
    try:
        d = rawj(f"https://huggingface.co/api/models?search={urllib.parse.quote(q)}&limit=8&sort=downloads&direction=-1")
        for m in d:
            print(json.dumps({"q": q, "id": m.get("modelId"), "dl": m.get("downloads"),
                              "likes": m.get("likes"), "created": (m.get("createdAt") or "")[:10]},
                             ensure_ascii=False), flush=True)
    except Exception as e:
        print(json.dumps({"q": q, "err": str(e)}, ensure_ascii=False), flush=True)
