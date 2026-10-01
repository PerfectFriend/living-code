import json, urllib.request

def gh(url):
    req = urllib.request.Request(url, headers={"User-Agent": "prof-check", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.load(r)

for q in ["RRSI+self-improvement+agent+harness", "halfspace+solid+modeling+distance+fields", "coding+agent+elixir"]:
    print("### QUERY:", q)
    try:
        d = gh(f"https://api.github.com/search/repositories?q={q}&sort=updated&per_page=5")
        for r in d.get("items", [])[:5]:
            lic = (r.get("license") or {}).get("spdx_id")
            print(f"  {r['full_name']} ★{r['stargazers_count']} {lic} pushed={r['pushed_at']} | {(r.get('description') or '')[:110]}")
    except Exception as e:
        print("  ERR", e)
    print()

for repo in ["matteing/opal", "mattkeeter/halfspace"]:
    try:
        d = gh(f"https://api.github.com/repos/{repo}")
        print(repo, "★", d.get("stargazers_count"), (d.get("license") or {}).get("spdx_id"), d.get("pushed_at"), "|", d.get("description"))
    except Exception as e:
        print(repo, "ERR", e)
