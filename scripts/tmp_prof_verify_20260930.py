#!/usr/bin/env python3
"""Живая проверка упаковки/публикации: HF Hub, npm, crates.io, PyPI, GitHub search."""
import json
import urllib.request
import urllib.error
import urllib.parse

UA = {"User-Agent": "professor-livecode/1.0"}


def get(url, headers=None):
    h = dict(UA)
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, headers=h)
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.load(r)


checks = [
    ("HF jeff-0.8b", "https://huggingface.co/api/models/mstrasser/Jeff-Qwen3.5-0.8B"),
    ("HF jeff-2b", "https://huggingface.co/api/models/mstrasser/Jeff-Qwen3.5-2B"),
    ("HF jeff-gemma", "https://huggingface.co/api/models/mstrasser/Jeff-Gemma4-E2B"),
    ("HF jeff-chess", "https://huggingface.co/api/models/mstrasser/Jeff-Qwen3.5-0.8B-Chess"),
]
for name, url in checks:
    try:
        d = get(url)
        print(json.dumps({"check": name, "ok": True, "downloads": d.get("downloads"),
                          "likes": d.get("likes"), "lastModified": (d.get("lastModified") or "")[:19],
                          "created": (d.get("createdAt") or "")[:10],
                          "license": (d.get("cardData") or {}).get("license"),
                          "files": len(d.get("siblings") or [])}, ensure_ascii=False), flush=True)
    except Exception as e:
        print(json.dumps({"check": name, "ok": False, "err": str(e)}, ensure_ascii=False), flush=True)

registries = [
    ("npm x-scraper-no-api", "https://registry.npmjs.org/x-scraper-no-api"),
    ("npm @joinartisanvent/x-scraper-no-api", "https://registry.npmjs.org/@joinartisanvent%2Fx-scraper-no-api"),
    ("crates seiso", "https://crates.io/api/v1/crates/seiso"),
    ("pypi seiso", "https://pypi.org/pypi/seiso/json"),
    ("npm @scarletkc/seiso", "https://registry.npmjs.org/@scarletkc%2Fseiso"),
    ("pypi intent-router", "https://pypi.org/pypi/intent-router/json"),
    ("pypi autojev", "https://pypi.org/pypi/autojev/json"),
    ("pypi jeff", "https://pypi.org/pypi/jeff/json"),
]
for name, url in registries:
    try:
        d = get(url)
        if "crates.io" in url:
            c = d.get("crate", {})
            info = {"max_version": c.get("max_version"), "downloads": c.get("downloads"),
                    "updated": (c.get("updated_at") or "")[:10]}
        elif "pypi" in url:
            info = {"version": d["info"]["version"], "summary": (d["info"]["summary"] or "")[:80],
                    "requires_python": d["info"].get("requires_python")}
        else:
            latest = d.get("dist-tags", {}).get("latest")
            info = {"version": latest, "modified": (d.get("time", {}).get("modified") or "")[:10]}
        print(json.dumps({"check": name, "ok": True, **info}, ensure_ascii=False), flush=True)
    except urllib.error.HTTPError as e:
        print(json.dumps({"check": name, "ok": False, "http": e.code}, ensure_ascii=False), flush=True)
    except Exception as e:
        print(json.dumps({"check": name, "ok": False, "err": str(e)}, ensure_ascii=False), flush=True)

print("\n=== GITHUB SEARCH ===", flush=True)
searches = [
    "jeff decision model calibrated qwen",
    "x scraper twitter no api playwright",
    "systemone decision api",
]
for q in searches:
    try:
        d = get("https://api.github.com/search/repositories?q=" + urllib.parse.quote(q) + "&sort=stars&per_page=5",
                {"Accept": "application/vnd.github+json"})
        for it in d.get("items", []):
            print(json.dumps({"q": q[:28], "repo": it["full_name"], "stars": it["stargazers_count"],
                              "created": it["created_at"][:10], "pushed": it["pushed_at"][:10],
                              "lic": (it.get("license") or {}).get("spdx_id"),
                              "desc": (it.get("description") or "")[:110]}, ensure_ascii=False), flush=True)
    except Exception as e:
        print(json.dumps({"q": q, "err": str(e)}, ensure_ascii=False), flush=True)
