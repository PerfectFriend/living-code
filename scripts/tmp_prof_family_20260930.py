#!/usr/bin/env python3
"""Разведка семейства systemone/Jev-совместимых решателей (свежие репо) + сверка с нашим laya_bridge."""
import json
import urllib.request
import urllib.parse

UA = {"User-Agent": "professor-livecode/1.0"}


def get(url, headers=None):
    h = dict(UA)
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, headers=h)
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.read().decode("utf-8", "ignore")


def getj(url, headers=None):
    h = dict(UA)
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, headers=h)
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.load(r)


print("=== repo meta + README head (family systemone) ===", flush=True)
family = ["alvarobartt/sys1", "chaitin/Decis", "aleskxyz/kev-onnx", "org2AI/wald-4b",
          "thusinh1969/BrighTO_Router", "marsojuji-cmyk/intent-spec"]
for r in family:
    try:
        d = getj(f"https://api.github.com/repos/{r}", {"Accept": "application/vnd.github+json"})
        stars = d["stargazers_count"]
        branch = d.get("default_branch", "main")
        readme = ""
        for cand in ["README.md", "readme.md", "README.MD"]:
            try:
                readme = get(f"https://raw.githubusercontent.com/{r}/{branch}/{cand}")
                break
            except Exception:
                continue
        lines = [ln for ln in readme.splitlines() if ln.strip()][:22]
        print(json.dumps({"repo": r, "stars": stars, "lang": d.get("language"),
                          "lic": (d.get("license") or {}).get("spdx_id"),
                          "created": d["created_at"][:10], "pushed": d["pushed_at"][:10],
                          "readme_lines": len(readme.splitlines())}, ensure_ascii=False), flush=True)
        for ln in lines:
            print("   | " + ln[:170], flush=True)
        # ищем упоминания laya/kev/jev/TypeSafe
        low = readme.lower()
        for kw in ["laya", "kev", "jev", "typesafe", "systemone", "calibrat"]:
            if kw in low:
                print(f"   ~~ mentions {kw}: {low.count(kw)}", flush=True)
    except Exception as e:
        print(json.dumps({"repo": r, "err": str(e)}, ensure_ascii=False), flush=True)
    print("-" * 60, flush=True)

print("\n=== GitHub search: laya / kev decision models ===", flush=True)
for q in ["laya decision model", "kev decision model systemone", "jev systemone endpoint"]:
    try:
        d = getj("https://api.github.com/search/repositories?q=" + urllib.parse.quote(q) +
                 "&sort=stars&per_page=6", {"Accept": "application/vnd.github+json"})
        print(json.dumps({"q": q, "total": d.get("total_count")}, ensure_ascii=False), flush=True)
        for it in d.get("items", []):
            print(json.dumps({"repo": it["full_name"], "stars": it["stargazers_count"],
                              "created": it["created_at"][:10],
                              "desc": (it.get("description") or "")[:130]}, ensure_ascii=False), flush=True)
    except Exception as e:
        print(json.dumps({"q": q, "err": str(e)}, ensure_ascii=False), flush=True)
