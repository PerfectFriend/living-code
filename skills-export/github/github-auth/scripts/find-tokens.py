#!/usr/bin/env python3
"""Find GitHub PATs stored in plaintext on this machine and validate them.

Used when the OS keyring is locked and gh/git hang on token reads (see
references/gh-token-keyring.md). Scans the places plaintext tokens actually hide,
validates each candidate against GET /user, and prints a MASKED report: prefix,
length, token kind, login, scopes, push permission on requested repos.
Token values are never printed and never written anywhere.

Usage:
  python3 find-tokens.py [--repo OWNER/REPO]... [--root DIR]... [--deep]

Sources, in hit-rate order:
  1. credentialed remote URLs  https://<user>:<token>@github.com/... in .git/config
     under the roots (default ~/Projects, ~/LivingCode)
  2. Klipper clipboard history  ~/.local/share/klipper/history*.sqlite* (pasted PATs
     persist in the raw blobs)
  3. env/credential files      ~/.git-credentials, ~/.hermes/.env*, profile envs,
     gh / github-desktop hosts.yml, shell history, /proc/<pid>/environ
  4. git blob history (--deep) git cat-file --batch-all-objects --batch per repo.
     Prefixed tokens ONLY — bare 40-hex strings are git object hashes, not tokens.
"""
import argparse
import glob
import json
import os
import re
import ssl
import subprocess
import sys
import urllib.request

PAT = re.compile(r"(ghp_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_{40,}|gho_[A-Za-z0-9]{36}|ghu_[A-Za-z0-9]{36})")
CRED_URL = re.compile(r"https?://([^/@\s:]+):([^/@\s]+)@github\.com")
CTX = ssl.create_default_context()
SKIP_DIRS = {".git", "node_modules", "build", ".dart_tool", "__pycache__", "venv",
             "site-packages", ".pub-cache", ".npm", ".gradle", "target", "Pods", "dist"}
MAX_FILE = 4_000_000


def api(path, tok):
    req = urllib.request.Request(
        "https://api.github.com" + path,
        headers={"Authorization": "Bearer " + tok, "User-Agent": "find-tokens",
                 "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(req, timeout=20, context=CTX) as r:
            return r.status, r.read(80000).decode("utf-8", "replace"), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read(300).decode("utf-8", "replace"), dict(e.headers)
    except Exception as e:
        return None, repr(e)[:80], {}


def read_bytes(path):
    try:
        if os.path.getsize(path) > MAX_FILE:
            return None
        with open(path, "rb") as f:
            return f.read()
    except OSError:
        return None


def collect(roots, deep):
    cands = {}  # token -> (source, note)

    def add(tok, source, note=""):
        cands.setdefault(tok, (source, note))

    # 1. credentialed remote URLs in .git/config
    for root in roots:
        for dp, dn, fn in os.walk(root):
            dn[:] = [d for d in dn if d not in SKIP_DIRS]
            if ".git" in dn:
                data = read_bytes(os.path.join(dp, ".git", "config"))
                if data:
                    for user, pw in CRED_URL.findall(data.decode("utf-8", "replace")):
                        if PAT.fullmatch(pw):
                            add(pw, os.path.join(dp, ".git", "config"), "user=" + user)

    # 2. clipboard history (klipper)
    for p in glob.glob(os.path.expanduser("~/.local/share/klipper/history*.sqlite*")):
        data = read_bytes(p)
        if data:
            for m in PAT.finditer(data.decode("utf-8", "replace")):
                add(m.group(1), p, "clipboard-history")

    # 3. env/credential files
    files = (glob.glob(os.path.expanduser("~/.git-credentials"))
             + glob.glob(os.path.expanduser("~/.hermes/.env*"))
             + glob.glob(os.path.expanduser("~/.hermes/profiles/*/.env*"))
             + glob.glob(os.path.expanduser("~/.config/gh/hosts.yml"))
             + glob.glob(os.path.expanduser("~/.config/github-desktop/hosts.yml"))
             + glob.glob(os.path.expanduser("~/.bash_history"))
             + glob.glob(os.path.expanduser("~/.zsh_history")))
    for p in files:
        data = read_bytes(p)
        if data:
            for m in PAT.finditer(data.decode("utf-8", "replace")):
                add(m.group(1), p)

    # process environments
    for d in glob.glob("/proc/[0-9]*"):
        data = read_bytes(d + "/environ")
        if data:
            for m in PAT.finditer(data.decode("utf-8", "replace")):
                add(m.group(1), d + "/environ")

    # 4. git blob history (opt-in)
    if deep:
        for root in roots:
            for dp, dn, fn in os.walk(root):
                dn[:] = [d for d in dn if d not in SKIP_DIRS]
                if ".git" in dn:
                    dn.remove(".git")
                    try:
                        out = subprocess.run(
                            ["git", "-C", dp, "cat-file", "--batch-all-objects", "--batch"],
                            capture_output=True, timeout=600).stdout
                    except Exception:
                        continue
                    for m in PAT.finditer(out.decode("utf-8", "replace")):
                        add(m.group(1), dp + " (git history)")
    return cands


def main():
    ap = argparse.ArgumentParser(description="Find and validate GitHub PATs on disk (masked output).")
    ap.add_argument("--repo", action="append", default=[], metavar="OWNER/REPO",
                    help="repo to check push permission for (repeatable)")
    ap.add_argument("--root", action="append", default=[], metavar="DIR",
                    help="directory to scan for repos (repeatable; default ~/Projects, ~/LivingCode)")
    ap.add_argument("--deep", action="store_true", help="also scan full git blob history")
    args = ap.parse_args()

    if args.root:
        roots = args.root
    else:
        roots = [os.path.expanduser(p) for p in ("~/Projects", "~/LivingCode")]
    roots = [r for r in roots if os.path.isdir(r)]
    if not roots:
        print("no scan roots exist; pass --root DIR")
        sys.exit(2)

    cands = collect(roots, args.deep)
    print(f"roots: {roots}")
    print(f"candidates: {len(cands)}")
    valid = 0
    for tok, (src, note) in sorted(cands.items()):
        st, body, hdr = api("/user", tok)
        login = None
        if st == 200:
            try:
                login = json.loads(body).get("login")
            except Exception:
                pass
        kind = "fine-grained(repo-scoped)" if tok.startswith("github_pat_") else "classic"
        print(f"  {tok[:4]}..{tok[-2:]} len={len(tok)} [{kind}] status={st} login={login} src={src} {note}")
        if st != 200:
            continue
        valid += 1
        print(f"    scopes: {hdr.get('X-Oauth-Scopes') or '(fine-grained: check /user/repos)'}")
        for repo in args.repo:
            s, b, _ = api("/repos/" + repo, tok)
            perm = ""
            if s == 200:
                try:
                    p = json.loads(b).get("permissions", {})
                    perm = f" push={p.get('push')} admin={p.get('admin')}"
                except Exception:
                    pass
            print(f"    {repo} -> {s}{perm}")
    print(f"valid tokens: {valid}/{len(cands)}")
    sys.exit(0 if valid else 1)


if __name__ == "__main__":
    main()
