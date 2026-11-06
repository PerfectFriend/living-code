# Publishing a standalone library repo (e.g. the in-app keyboard)

The standalone library project (e.g. `~/Projects/MatrixKeyboard`) is published as its
own private GitHub repo so other apps can integrate it without the fork. Layout and flow:

## Repo layout

```
README.md                  — what it is, feature list, quick start, privacy claim
.gitignore                 — build/, .gradle/, .kotlin/, local.properties, *.iml, .idea/
settings.gradle.kts        — standalone build (own pluginManagement, AGP 9.x is fine here)
build.gradle.kts
keyboard/
  build.gradle.kts         — module deps pinned to what a consumer's cache has; keep minimal
  src/main/AndroidManifest.xml   — EMPTY (no service, no permission)
  src/main/java/<pkg>/StandardKeyboard.kt
docs/
  API.md                   — public API surface (sealed key types, composable signature)
  INTEGRATION.md           — step-by-step integration into any app, incl. KMP/offline pitfalls
                             (plugin versions from the CONSUMER's pluginManagement, deps pinned to
                             the consumer's Gradle cache, no `package=` in library manifest,
                             how to disable the system IME per field)
  PRIVACY-AUDIT.md         — interception checklist + the grep commands to re-verify
  CHANGELOG.md             — fixes with the mechanism, not incident narration
```

Doc roles: README sells + quick start; `docs/INTEGRATION.md` is the one developers follow;
`docs/PRIVACY-AUDIT.md` is the gate before trusting the lib. Keep exactly one integration
guide — fold old standalone .md files into `docs/INTEGRATION.md` and delete them.

## Commands

```bash
cd ~/Projects/MatrixKeyboard
git init -b main && git add -A && git commit -m "feat: ..."
gh repo create OWNER/in-app-keyboard --private --description "..."
git remote add origin https://github.com/OWNER/in-app-keyboard.git
git push -u origin main
# verify server-side, never trust the push output alone:
gh api repos/OWNER/in-app-keyboard --jq '{private, default_branch, pushed_at}'
gh api repos/OWNER/in-app-keyboard/contents --jq '.[].name'
gh api repos/OWNER/in-app-keyboard/contents/docs --jq '.[].name'
```

Which OWNER: check `gh api user --jq .login` first — `gh repo create OWNER/...` uses the
ACTIVE account; if a second account's token in `hosts.yml` is stale (see github-auth),
the repo lands under the active one. State the actual owner in the report.

## Rules

- Scan staged content for secrets before pushing (push protection will reject the whole
  push on a leaked key pattern): `git diff --cached | grep -cE '^\+.*(ghp_[A-Za-z0-9]{36}|sk-[A-Za-z0-9]{20,})'` → must be 0.
- Never print token values while extracting them from `~/.config/gh/hosts.yml`.
- The library source in the repo must be byte-identical to the improved vendored copy in
  the fork (sync-back rule, SKILL.md step 7) — one source of truth for fixes.
