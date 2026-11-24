---
name: code-audit
description: "Use when asked to audit a codebase from GitHub for security."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [audit, security, code-review, go, static-analysis, vulnerability, github]
---

# Code Audit — Deep Repo Security & Quality Sweep

**Trigger:** "audit this repo", "security review of <project>", "clone from GitHub and audit the code", "find vulnerabilities in <codebase>", "deep audit".

## Workflow (order matters)

1. **Recon** — locate the repo.
   - `gh auth status` (confirm auth)
   - `gh repo list <owner> --limit 50 | grep -i <keyword>`
   - `gh repo clone <owner>/<repo> <dir>`
   - If multiple candidates, clone all, pick the one with the real code (e.g. presence of `AUDIT-REPORT.md`, `cmd/`, `internal/`).
2. **Build** — `go build ./...` (or language equivalent). Run BARE (no `| tail` — masks exit code).
   - Watch for `//go:embed <file>` where the asset is absent from git → fresh clone breaks. Create a minimal stub to unblock, record as a finding (build-on-clean-clone break).
3. **Vet** — `go vet ./...`.
4. **Test** — `go test ./...`; capture FAILs with `file:line`. Don't mask exit codes.
5. **Security sweep** — see `references/audit-checklist.md` for grep patterns per vulnerability class.
   - **Java/Spring specific:** check `grep -rn "SecurityFilterChain\|@EnableWebSecurity\|@PreAuthorize" --include=*.java` — zero hits on a project with REST endpoints = CRITICAL open API. Also check `server.address` / `server.port` in `application.yaml` — missing `server.address` on Spring Boot 2.7+ means `0.0.0.0` (all interfaces).
   - **Multi-module repos:** grep per module (`module-a/src/`, `module-b/src/`) — root-level grep misses nested `pom.xml` / `build.gradle` contexts.
6. **Quality sweep** — `TODO`/`FIXME`, `panic(`, `os.Exit`, unhandled errors, shared state without mutex (race conditions), dead code.
7. **Report** — severity-ranked (CRITICAL / HIGH / MEDIUM), each with `file:line`, exploit PoC (curl), and concrete fix. Use `templates/audit-report.md`.

## Key pitfalls (learned this session)
- **Ссылки в дефект-реестрах разрешай от корня проекта, а не от корня workspace.** Проверка `root/d['file']` дала 6 ложных «мёртвых ссылок»: пути в реестре вида `scripts/conveyor.py` относительны к orchestration/, а не к LivingCode/. Пеerness reported dead-ref сверь корень с тем, откуда писался реестр.
- **Частичный security-фикс — отдельный класс дефекта.** Коммит «shell=True убран, allowlist» закрыл только test_command, а cli_checks того же внешнего JSON так и остался на shell=True (l3_critic.py:158). После фикса синка с внешними данными grep все синки, а не первый.
- **Проверяй гейт, а не его квитанцию:** CI-гейт может «проходить» с ошибками 0, но звать зависимый скрипт без обязамых аргументов (argparse rc=2) — статус всегда error. Сверяй фактическую командную строку вызова с требуемыми args вызываемого скрипта.

- **Auth bypass via Host header**: middleware that gates on `r.Host` suffix (`.onion` / `.local`) is spoofable — `curl -H "Host: admin.onion"` http://host:port/protected`. Auth MUST check `r.RemoteAddr` IP (or proxy-validated client IP), never the Host string.
- **Financial endpoints without signature verification**: if `WalletSend`/`Transfer` accepts `{from,to,amount}` and calls the ledger WITHOUT verifying an Ed25519/HMAC signature, anyone who knows a `pubkey` can drain it. Always require + verify signature before mutating balances.
- **Rate-limiter trusting `X-Forwarded-For`** without a trusted-proxy allowlist → trivial bypass (send arbitrary XFF). Only trust XFF from known upstream IPs.
- **Default credentials** on fresh install (e.g. lock code `123456`) — flag, recommend random-on-first-run + forced change.
- **`//go:embed` assets missing from git** → build fails on clean clone (real finding, not just local).
- **Vault / file-count logic counting its own reserve/sparse file** → self-inflicted test failures.
- **web_extract may fail** with "DuckDuckGo (ddgs) is a search-only backend and cannot extract URL content" — fall back to `web_search` (returns usable snippets) or set `web.extract_backend: firecrawl|tavily|exa|parallel`. Do NOT conclude the tool is broken.
- **Java/Spring: zero Spring Security on a repo with REST endpoints** = CRITICAL. The absence of `SecurityFilterChain` / `@EnableWebSecurity` / `@PreAuthorize` means every `@PostMapping` / `@DeleteMapping` is open to the network if the server binds to `0.0.0.0` (Spring Boot 2.7+ default). Check `server.address` / `server.port` in `application.yaml`.
- **Java: SQL built via `String.format` / `.formatted()`** — even if the variable is bounded (e.g. `safeLimit`), the pattern is wrong and will become exploitable when the bound is removed. Always parameterize with `?`.
- **Java: `ProcessBuilder` with hardcoded args is OK** (e.g. docker-compose lifecycle) — flag only if user input reaches the command array.
- **Kill-switch not blocking background tasks**: a kill-switch flag that only skips order placement but leaves market data subscriptions, timers, and background tasks running can lead to wasted resources and unintended data collection. Ensure kill-switch terminates all active connections, cancels scheduled tasks, and shuts down background workers.
- **Severity must be weighted by REACHABILITY, not by the shape of the flaw alone.** Before ranking a finding CRITICAL, establish that the vulnerable code actually runs: is it deployed (a live address/service), does it compile in the project's own build, and is it reachable from an entry point? A contract with no deployment script and no address, or a module excluded from the build, cannot drain funds or leak secrets — report it as a real defect with the severity of the *unbuilt* surface, and state the reachability evidence next to it. Conversely, do not dismiss a "not deployed" claim without checking it: grep the repo for deploy scripts, addresses, build manifests and CI.
- **Verify the reporter's MECHANISM, not just the location.** A finding's described cause can be wrong while the underlying defect is real and worse (a decoder that silently returns corrupt data instead of erroring is more damaging than a reported panic). Read the cited code, state what actually happens, and report that — the report's value is the mechanism, not the echo of someone else's wording.
- **A static "no build/no test" audit must say so in the verdict** — mark every unverified claim (compile, runtime behaviour, deployment state) explicitly instead of implying it was checked.

## Verification
Re-run `go build ./...`, `go vet ./...`, `go test ./...` after fixes. Deliver the report as a file (MEDIA attachment) — matches project convention for audit deliverables.

## References
- `references/audit-checklist.md` — grep patterns for each vulnerability class.
- `references/python-fastapi-checklist.md` — FastAPI/Python-specific patterns.
- `references/multi-repo-park-audit.md` — cross-cutting audit pattern when the user asks to sweep MULTIPLE related codebases ("парк проектов"): LOC census, live-vs-dev `diff -rq` divergence, per-language hardcoded-path grep, Android permission census, stub-vs-impl gap by language. Use for "пройдись по кругу" / "обойди все проекты" style asks.
- `templates/audit-report.md` — report skeleton (severity table + per-finding structure).
