# CI Troubleshooting Quick Reference

Common CI failure patterns and how to diagnose them from the logs.

## Reading CI Logs

```bash
# With gh
gh run view <RUN_ID> --log-failed

# With curl — download and extract
curl -sL -H "Authorization: token $GITHUB_TOKEN" \
  https://api.github.com/repos/$GH_OWNER/$GH_REPO/actions/runs/<RUN_ID>/logs \
  -o /tmp/ci-logs.zip && unzip -o /tmp/ci-logs.zip -d /tmp/ci-logs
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

## Rust workspace + GitHub Actions pitfalls

Diagnose a failed run job-by-job, not by reading the whole log:

```bash
gh run list --limit 3 --json databaseId,status,conclusion,name,headSha -q '.[] | [.databaseId, .name, .status, .conclusion, .headSha[0:7]] | @tsv'
gh api repos/:owner/:repo/actions/runs/<RUN_ID>/jobs \
  -q '.jobs[] | select(.conclusion=="failure") | [.name, (.steps[]? | select(.conclusion=="failure") | .name)] | @tsv'
gh run view <RUN_ID> --log-failed   # only the failed steps' logs
```

- **Pinned toolchain vs toolchain action clash.** If the repo pins `rust-toolchain.toml` but a step uses `dtolnay/rust-toolchain@stable` (or vice versa), the action's toolchain wins and cross-targets break with `E0463 can't find crate core`. Fix: pass the pinned version to the action (`dtolnay/rust-toolchain@1.99.1`) and add targets explicitly: `rustup target add --toolchain <ver> <target>`.
- **Missing rust target** (`E0463 ... target may not be installed`, e.g. wasm32-unknown-unknown) — always `rustup target add <target>` as an explicit CI step before building for it.
- **Cross-compile to windows-gnu lacks system C libs** (`cannot find -lsqlite3` from rusqlite/arti). Fix in the crate, not the runner: add `[target.'cfg(target_os = "windows")'.dependencies] rusqlite = { version = "...", features = ["bundled"] }` so the amalgamation builds from source.
- **Tauri `generate_context!` panics when `src-tauri/gen` is gitignored and absent** in a fresh CI checkout. Create a placeholder before `cargo build`: `mkdir -p <app>/src-tauri/gen && cp <app>/src/index.html <app>/src-tauri/gen/index.html`.
- **Shell globs match tool binaries too.** A smoke step doing `./dist/*.AppImage --appimage-extract` also runs `appimagetool` if it was downloaded into the same dir — use the precise artifact pattern (`dist/<Product>-*.AppImage`) and add `set -x` + `ls` so the failing command is visible in the log.
- **Secret scanning.** `gitleaks/gitleaks-action@v2` now requires a license secret — use the docker image instead: `docker run --rm -v $PWD:/repo -v $PWD/.leaks:/out zricethezav/gitleaks:latest detect --source /repo --config /repo/.gitleaks.toml --exit-code 1 --report-path /out/leaks.json` (container /tmp is NOT visible outside — mount a dir for the report). Broad "N lowercase words in a row" rules false-positive on prose and BIP39 test vectors; use targeted rules (telegram bot token pattern `\d{8,10}:[A-Za-z0-9_-]{35}`, PEM `-----BEGIN ... PRIVATE KEY-----`) plus path allowlist for `node_modules/`, `target/`, lockfiles, test fixtures.
- **Known-broken milestone job** (e.g. an SDK action that no longer resolves) — mark it `continue-on-error: true` with a comment naming the milestone, so it reports but never fails the release run.
- **Never claim "pushed/LIVE" without comparing SHAs**: `L=$(git rev-parse HEAD); R=$(git ls-remote origin <branch> | cut -f1); [ "$L" = "$R" ] && echo LIVE` — a timed-out foreground command can commit locally while the push silently never ran.
- **Run the gates locally before pushing a CI fix** (`cargo test`, `cargo clippy -- -D warnings`, `yaml.safe_load` on the workflow) — a YAML typo costs a full runner cycle.

## Rust crate CI + crates.io release pipeline

- **Cargo flag placement.** Everything cargo parses must sit BEFORE the `--` separator: `cargo test --locked --features ffi -- --test-threads=1`. A `--features`/`--test` placed after `--` is handed to the test binary ("Unrecognized option: features"), and cargo accepts only ONE `--test` per invocation ("Option 'test' given more than once") — run extra test targets as separate commands.
- **`--offline` fails on a fresh runner.** GitHub runners have no vendored registry: "no matching package named `aead` found ... offline mode". Use `--locked` instead and commit `Cargo.lock`; after a dependency change regenerate the lock locally first, or the first `--locked` build fails with "cannot update the lock file ... because --locked was passed".
- **`cargo publish` refuses a dirty tree.** Keep generated artifacts out of the repo: write the SBOM to `$RUNNER_TEMP`, never track files under `target/`, add `/target/` to .gitignore — otherwise the publish step dies with "1 files in the working directory contain changes that were not yet committed".
- **Audit action needs `checks: write`.** `rustsec/audit-check` creates a check run; "Resource not accessible by integration" means the job's `permissions:` block is missing `checks: write` (plus `contents: read`). Keep the advisory allowlist in a committed `audit.toml` so the "0 vulnerabilities" claim has an artifact.
- **No absolute paths in tests.** A test writing to a machine-specific directory fails on the runner with ENOENT; use `std::env::temp_dir()` (TMPDIR-aware) and create the directory. Probe the suite with `TMPDIR=/tmp` to simulate the runner.
- **`set -euo pipefail` + `find` on a missing dir aborts before the fallback.** `find "$HOME/build" ...` returns non-zero when the dir does not exist, so the download fallback never runs — add `|| true` inside the substitution and verify the script with an empty `HOME`.
- **A release workflow that commits to main breaks the next push.** If the workflow commits a changelog to `main`, local pushes get "fetch first" rejections — `git fetch origin && git rebase origin/main` before pushing.
- **Publish from the tagged commit.** The publish step should `git checkout --detach "$TAG"` and publish exactly that tree; anything generated before the checkout must live outside the working directory.
- **crates.io metadata rules.** `categories` must be slugs from crates.io's own list (max 5); an unknown slug fails the publish with "category slugs are not currently supported". `homepage` is redundant with `repository` (warning). The account needs a verified email before the first publish.
- **Validate a registry token by publishing, not by probing.** crates.io's `/api/v1/me` answers API clients with HTTP 403 "this action can only be performed on the crates.io website" even for a valid token — that response says nothing about the token.
- **Rotate a leaked token end-to-end.** After the user rotates a registry token: `gh secret set CARGO_REGISTRY_TOKEN --repo OWNER/REPO --body "<new>"`, then prove it by running the real publish path (tag push → workflow) rather than by inspecting the secret.
- **Verify the published artifact, not just the API answer.** After a crates.io publish, download the package (`curl -sL https://crates.io/api/v1/crates/<name>/<ver>/download -o x.crate`) and compare `sha256sum x.crate` with the `checksum` the registry reports; a matching hash is the proof that the uploaded bytes are the tagged bytes.
