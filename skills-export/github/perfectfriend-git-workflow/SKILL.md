---
name: perfectfriend-git-workflow
description: Push to PerfectFriend GitHub via browser (owner in Chrome).
---

# GitHub Push — PerfectFriend Account

**Trigger**: Push to PerfectFriend GitHub repos (`github.com/PerfectFriend/...`)

**Critical**: Plain `git` CLI push works when `gh auth status` shows **PerfectFriend as the active account** and the OS keyring is unlocked — verify afterwards with `git ls-remote origin` + `gh api repos/PerfectFriend/<REPO>/commits/<branch>`. Browser automation is the fallback when CLI fails or pushes as the wrong user.

---

## Workflow

### 1. Local prep
```bash
cd <repo-dir>
# First push of a folder that is not a git repo yet (empty remote):
git init -b main && git remote add origin https://github.com/PerfectFriend/<REPO>.git
# Secrets gate BEFORE staging: .env / local.properties / keystores must be covered by .gitignore
git check-ignore .env local.properties   # if NOT IGNORED — fix .gitignore first, never commit secrets
git add -A
# Sanity check: staged payload must be source-sized; build/ .gradle/ .kotlin/ must not be in
git ls-files | xargs du -ch | tail -1
git -c user.name="PerfectFriend" -c user.email="perfectfriend@users.noreply.github.com" commit -m "msg"
git push -u origin main
```

### 2. Browser verify & merge
```python
browser_navigate("https://github.com/PerfectFriend/<REPO>")
# Check branch, switch if needed
# If main != master: /compare/main...master → Create PR → Merge
# Or Settings → Branches → Switch default to master
```

### 3. Always verify
- `raw.githubusercontent.com/PerfectFriend/<REPO>/main/README.md`
- Check banners, language switcher, content

---

## Key Patterns

### Switch default branch (browser)
Settings → Branches → Default branch → Switch to master

### Merge master into main (browser)
Compare → base: main, compare: master → Create PR → Merge

### Keep banners/assets
- Assets in `assets/` (banner-header.png, banner-footer.png)
- README: `![Alt](assets/banner-header.png)` in `<div align="center">`
- **Top banner** after language switcher, **bottom banner** before license
- Never delete assets folder

---

## Anti-Patterns (DON'T)

❌ `git push origin master` assumes default branch update
❌ Push without server-side verification — `git ls-remote origin` must show your local HEAD SHA (browser / raw check is the fallback)
❌ Delete `assets/` or banner images
❌ **Forget banners when rewriting README**
❌ **Forget to update all 3 language READMEs**
❌ Assume `main` == `master` content
❌ Push without `raw.githubusercontent.com` check

---

## Files to Track

```
README.md          # English (default) with language switcher
README.ru.md       # Russian with language switcher
README.es.md       # Spanish with language switcher
assets/
  banner-header.png
  banner-footer.png
```

---

## Known PerfectFriend Repos

| Repo | Default Branch |
|------|----------------|
| AISuperGuard | main |
| the-grimoire | main |
| the-isle | main |
| royal-isle | main |

---

## Remember

> **Verify every push server-side**: `git ls-remote origin` must show your local HEAD SHA, and `gh api repos/PerfectFriend/<REPO>/contents/<file>` must return the new content. Browser / raw.githubusercontent.com check is the fallback when CLI verification is impossible.