#!/usr/bin/env python3
"""Живая разведка: GitHub API + HN Algolia по очереди прохода 14."""
import json
import urllib.request
import urllib.parse

UA = {"User-Agent": "professor-livecode/1.0", "Accept": "application/vnd.github+json"}


def get(url, headers=UA, timeout=25):
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


repos = [
    "scarletkc/seiso",
    "mstrasser/Jeff",
    "angel291592/Intent-Router",
    "JoinArtisanVent/x-scraper-no-api",
    "denis-pplx/autojev",
]
print("=== GITHUB REPOS ===", flush=True)
for r in repos:
    try:
        d = get(f"https://api.github.com/repos/{r}")
        lic = (d.get("license") or {}).get("spdx_id")
        print(json.dumps({
            "repo": d["full_name"], "stars": d["stargazers_count"], "forks": d["forks_count"],
            "lang": d.get("language"), "license": lic, "created": d["created_at"][:10],
            "pushed": d["pushed_at"][:10], "topics": d.get("topics", [])[:6],
            "desc": (d.get("description") or "")[:160],
        }, ensure_ascii=False), flush=True)
    except Exception as e:
        print(json.dumps({"repo": r, "error": str(e)}, ensure_ascii=False), flush=True)

print("\n=== GITHUB SEARCH (recent, high-signal) ===", flush=True)
queries = [
    "zero-shot classification small model calibrated decision created:>2026-09-20",
    "markdown linter ai docs agent created:>2026-09-15",
    "intent spec agent routing created:>2026-09-15",
]
for q in queries:
    try:
        d = get("https://api.github.com/search/repositories?q=" + urllib.parse.quote(q) + "&sort=stars&order=desc&per_page=5")
        for it in d.get("items", []):
            print(json.dumps({"q": q[:30], "repo": it["full_name"], "stars": it["stargazers_count"],
                              "lang": it.get("language"), "pushed": it["pushed_at"][:10],
                              "desc": (it.get("description") or "")[:120]}, ensure_ascii=False), flush=True)
    except Exception as e:
        print(json.dumps({"q": q, "error": str(e)}, ensure_ascii=False), flush=True)

print("\n=== HN ALGOLIA (since 2026-09-26) ===", flush=True)
import time
since = int(time.mktime(time.strptime("2026-09-26", "%Y-%m-%d")))
for q in ["Jeff classifier", "seiso markdown", "intent router agent", "x scraper no api", "calibrated classifier decision model"]:
    try:
        d = get("https://hn.algolia.com/api/v1/search?query=" + urllib.parse.quote(q) +
                "&tags=story&numericFilters=created_at_i%3E" + str(since))
        hits = d.get("hits", [])[:6]
        print(json.dumps({"q": q, "n": d.get("nbHits"), "hits": [
            {"t": h["title"][:90], "p": h.get("points"), "d": (h.get("created_at") or "")[:10], "u": h.get("url")}
            for h in hits]}, ensure_ascii=False), flush=True)
    except Exception as e:
        print(json.dumps({"q": q, "error": str(e)}, ensure_ascii=False), flush=True)
