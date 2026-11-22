# CI Troubleshooting Quick Reference

Common CI failure patterns and how to diagnose them from the logs.

## Reading CI Logs

```bash
# With gh
gh run view <RUN_ID> --log-failed

# With curl — download and extract
curl -sL -H "Authorization: token $GITHUB_TOKEN" \
  https://api.github.com/repos/$GH_OWNER/$GH_REPO/actions/runs/<RUN_ID>/logs \
  -o ~/.hermes/cache/scratch/ci-logs.zip && unzip -o ~/.hermes/cache/scratch/ci-logs.zip -d ~/.hermes/cache/scratch/ci-logs
```

## Common Failure Patterns

### Test Failures

**Signatures in logs:**
```
FAILED tests/test_foo.py::test_bar - AssertionError
E       assert 42 == 43
ERROR tests/test_foo.py - ModuleNotFoundError
```

**Diagnosis:**
1. Find the test file and line number from the traceback
2. Use `read_file` to read the failing test
3. Check if it's a logic error in the code or a stale test assertion
4. Look for `ModuleNotFoundError` — usually a missing dependency in CI

**Common fixes:**
- Update assertion to match new expected behavior
- Add missing dependency to requirements.txt / pyproject.toml
- Fix flaky test (add retry, mock external service, fix race condition)

---

### Lint / Formatting Failures

**Signatures in logs:**
```
src/auth.py:45:1: E302 expected 2 blank lines, got 1
src/models.py:12:80: E501 line too long (95 > 88 characters)
error: would reformat src/utils.py
```

**Diagnosis:**
1. Read the specific file:line numbers mentioned
2. Check which linter is complaining (flake8, ruff, black, isort, mypy)

**Common fixes:**
- Run the formatter locally: `black .`, `isort .`, `ruff check --fix .`
- Fix the specific style violation by editing the file
- If using `patch`, make sure to match existing indentation style

---

### Type Check Failures (mypy / pyright)

**Signatures in logs:**
```
src/api.py:23: error: Argument 1 to "process" has incompatible type "str"; expected "int"
src/models.py:45: error: Missing return statement
```

**Diagnosis:**
1. Read the file at the mentioned line
2. Check the function signature and what's being passed

**Common fixes:**
- Add type cast or conversion
- Fix the function signature
- Add `# type: ignore` comment as last resort (with explanation)

---

### Build / Compilation Failures

**Signatures in logs:**
```
ModuleNotFoundError: No module named 'some_package'
ERROR: Could not find a version that satisfies the requirement foo==1.2.3
npm ERR! Could not resolve dependency
```

**Diagnosis:**
1. Check requirements.txt / package.json for the missing or incompatible dependency
2. Compare local vs CI Python/Node version

**Common fixes:**
- Add missing dependency to requirements file
- Pin compatible version
- Update lockfile (`pip freeze`, `npm install`)

---

### Permission / Auth Failures

**Signatures in logs:**
```
fatal: could not read Username for 'https://github.com': No such device or address
Error: Resource not accessible by integration
403 Forbidden
```

**Diagnosis:**
1. Check if the workflow needs special permissions (token scopes)
2. Check if secrets are configured (missing `GITHUB_TOKEN` or custom secrets)

**Common fixes:**
- Add `permissions:` block to workflow YAML
- Verify secrets exist: `gh secret list` or check repo settings
- For fork PRs: some secrets aren't available by design

---

### Timeout Failures

**Signatures in logs:**
```
Error: The operation was canceled.
The job running on runner ... has exceeded the maximum execution time
```

**Diagnosis:**
1. Check which step timed out
2. Look for infinite loops, hung processes, or slow network calls

**Common fixes:**
- Add timeout to the specific step: `timeout-minutes: 10`
- Fix the underlying performance issue
- Split into parallel jobs

---

### Docker / Container Failures

**Signatures in logs:**
```
docker: Error response from daemon
failed to solve: ... not found
COPY failed: file not found in build context
```

**Diagnosis:**
1. Check Dockerfile for the failing step
2. Verify the referenced files exist in the repo

**Common fixes:**
- Fix path in COPY/ADD command
- Update base image tag
- Add missing file to `.dockerignore` exclusion or remove from it

---

## Auto-Fix Decision Tree

```
CI Failed
├── Test failure
│   ├── Assertion mismatch → update test or fix logic
│   └── Import/module error → add dependency
├── Lint failure → run formatter, fix style
├── Type error → fix types
├── Build failure
│   ├── Missing dep → add to requirements
│   └── Version conflict → update pins
├── Permission error → update workflow permissions (needs user)
└── Timeout → investigate perf (may need user input)
```

## Re-running After Fix

```bash
git add <fixed_files> && git commit -m "fix: resolve CI failure" && git push

# Then monitor
gh pr checks --watch 2>/dev/null || \
  echo "Poll with: curl -s -H 'Authorization: token ...' https://api.github.com/repos/.../commits/$(git rev-parse HEAD)/status"
```

---

## GitHub Actions on a Rust + desktop-app monorepo

### Inspecting runs and jobs

- **`gh ... -q/--jq` REQUIRES `--json` in the same call** — without it the query is rejected ("cannot use `--jq` without specifying `--json`"), and `gh api .../jobs -q '...'` without `--json` returns a misleading 404 instead of data. Always pair them: `gh run list --json databaseId,status,conclusion,name,headSha -q '.[] | [.databaseId,.status,.conclusion,.name,.headSha[0:7]] | @tsv'`.
- **`--workflow` matches the exact workflow NAME** — if the name drifts the filter silently matches nothing; list unfiltered (`gh run list --limit 5 --json ...`) and read `name` from the output instead.
- **Job-level conclusions:** `gh api repos/:owner/:repo/actions/runs/<id>/jobs --json jobs -q '.jobs[] | [.name, (.conclusion // "running")] | @tsv'` — a run can be `completed/failure` while individual jobs show exactly which stage broke.
- **Watch one run with `gh run watch <id>`**; for status checks spread across turns, ONE background poll loop beats N one-shot sleep jobs — each one-shot costs a round-trip and its output is stale on arrival.

### Rust targets and cross-compiles
- **`cargo build --target wasm32-unknown-unknown` failing with "could not compile `cfg-if`/`subtle`/`typenum`" means the TARGET is not installed, not that the code is broken** — the error names leaf crates. Fix: `rustup target add wasm32-unknown-unknown` as a workflow step BEFORE the build, then assert the artifact exists (`ls target/wasm32-unknown-unknown/release/*.wasm`).
- **rusqlite cross-compiled to Windows needs `bundled` for that target only** — `[target.'cfg(windows)'.dependencies] rusqlite = { workspace = true, features = ["bundled"] }`; without it the linker hunts for a system sqlite3 the runner does not have.
- **Protect a manually-verified target with its own CI job** (tests + release build under that target) — otherwise the next refactor silently breaks it.

### Desktop (Tauri) frontend job in CI
- **Tauri v2 on `ubuntu-latest` needs the webkit/gtk dev packages via apt BEFORE the frontend build** — `libwebkit2gtk-4.1-dev libgtk-3-dev libayatana-appindicator3-dev librsvg2-dev` (adjust to the Tauri version's requirements); the failure otherwise surfaces as a missing `webkit2gtk` pkg-config deep inside the build.
- **If the release builder runs `npm ci --omit=dev`, everything the build path touches must be in `dependencies`, not `devDependencies`** — `@types/*` needed by `tsc` and runtime libs both; otherwise the release typecheck fails on missing types while local dev passes.

### Secret scanning in CI
- **Block on a WORKTREE scan only**: `gitleaks detect --source . --config .gitleaks.toml --no-git`. History scans false-positive on fixtures and golden test vectors (BIP39 seeds, wire hex) — keep history scans out of the blocking gate and allowlist fixture/test-vector paths in `.gitleaks.toml`.
- **Prefer targeted rules (token formats, PEM headers) over broad entropy/N-words rules** — entropy rules fire on prose and public test vectors, producing hundreds of noise hits that desensitize the gate.
- **Validate workflow YAML locally before pushing** (`python3 -c "import yaml; yaml.safe_load(open('.github/workflows/x.yml'))"`) — a syntax error burns a full CI cycle to discover.

### E2E smoke of a daemon (local or CI)
- Run the release binary against a scratch config via env overrides — `NEXXUS_CONFIG_DIR=$SCRATCH NEXXUS_STORE=$SCRATCH/store.redb NEXXUS_API_ADDR=127.0.0.1:4010 NEXXUS_P2P_ADDR=127.0.0.1:4001` plus rate-limit caps — start it backgrounded with a pid file, `sleep` for bind, run the smoke script, assert the `N/N passed` line, then `kill $(cat pidfile)`.
- **Verify the push itself before claiming anything about remote state**: `test "$(git rev-parse HEAD)" = "$(git ls-remote origin main | cut -f1)"` — a silently failed push leaves local and remote diverged with no error in the commit output, and every "it's live" claim then rests on nothing.
