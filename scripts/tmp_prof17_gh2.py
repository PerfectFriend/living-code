import json, urllib.request

def gh(url):
    req = urllib.request.Request(url, headers={"User-Agent": "prof-check", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.load(r)

for repo in ["google-research/rrsi", "mkeeter/halfspace", "matteing/opal"]:
    try:
        d = gh(f"https://api.github.com/repos/{repo}")
        print(repo, "| stars:", d.get("stargazers_count"), "| license:", (d.get("license") or {}).get("spdx_id"),
              "| pushed:", d.get("pushed_at"), "| created:", d.get("created_at"), "| lang:", d.get("language"))
        print("   ", d.get("description"))
    except Exception as e:
        print(repo, "ERR", e)

# opal README
try:
    d = gh("https://api.github.com/repos/matteing/opal/readme")
    import base64
    txt = base64.b64decode(d["content"]).decode("utf-8", "ignore")
    print("\n=== OPAL README (first 2500 chars) ===")
    print(txt[:2500])
except Exception as e:
    print("opal readme ERR", e)
