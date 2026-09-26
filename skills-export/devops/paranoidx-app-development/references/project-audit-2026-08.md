# Project audit 2026-08-24 — findings & evolution plan (PXNode/ParanoidX)

Full report delivered at `/home/thomas/ParanoidX/AUDIT-AND-EVOLUTION-2026-08-24.md`.
Baseline: go build/vet clean, 20 test packages green, race-build OK, live server healthy.

## Security findings (verified against live server)

1. HIGH — default admin password hardcoded: `internal/auth/store.go:167`
   `HashPassword("BabaYaga#878")` on first-run admin creation. Fix: random password
   generated at first start, printed once to stdout, force change.
2. HIGH — Host-header spoofing: `internal/middleware/middleware.go:41`
   `IsLocalOrOnionAccess` grants access when `r.Host` ends with `.onion`/`.local`.
   Exploit: `curl -H "Host: x.onion" http://IP:8080/api/...`. Fix: RemoteAddr only.
3. MEDIUM — rate limiter (`rate_limit_middleware.go`, `middleware/ratelimit.go`) exists
   but mounted nowhere; only login_backoff protects /api/auth/login. XFF/XRI trusted
   without allowlist → IP spoof for backoff bypass.
4. MEDIUM — `deleteConfigFile(type, path)` in bridge_chain.go does `os.Remove(path)` with
   arbitrary client-supplied path; no allowlist prefix check (unlike ConfigTestHandler).
5. MEDIUM — `importConfigFromURL` = SSRF primitive (http.Get any URL incl. loopback/metadata).
6. LOW — auth cookie `Secure:false` (acceptable onion-only); JWT secret handling is GOOD
   (random 32B, base64, file 0600, min-length check).

## Hygiene findings

- Binary `ParanoidX` committed/not ignored; .git 44 MB of binary history → BFG purge,
  gitignore `ParanoidX`, `*.bak*`, `*.backup`, `ranking.json`.
- 4 backup copies of main.js in assets/js caused past build breakage — delete after diffing.
- 21 hardcoded `/home/thomas` paths in cmd/+internal → `-webroot` flag or `//go:embed dashboard/`.
- Two SQLite drivers in go.mod (mattn/go-sqlite3 + modernc.org/sqlite) — pick one.
- 31 uncommitted files mixing dashboard work with px-chat/appstore edits.

## Evolution plan (agreed with user)

Phase 1 Security: S1/S2 fixes, path allowlists on delete/use/upload, SSRF guard,
mount rate limiter on /api/auth/*.
Phase 2 Hygiene: gitignore+history purge, -webroot/embed paths, one sqlite driver,
Makefile (build/test/vet/run/deploy), split commits.
Phase 3 Dashboard v2: cron-driven sub refresh inside node, "Apply best server" one-click
from ranking, ping/speed history charts (sqlite table), single frontend state layer.
Phase 4 Reliability: -race in CI loop, self-healing bridge auto-switch to next ranked
server on failure, full node config export/import.
Phase 5 Release: clean-machine build, installer, man page.

Verdict recorded: 7/10 — solid real-functionality core; close S1/S2 before exposing node.

## Audit workflow that worked (reusable)

1. build → vet → test → race-build (bare commands, no pipes masking exit codes).
2. Live probes of auth surface: curl each endpoint WITHOUT token, classify 401 vs open;
   health/version public is intentional.
3. Grep classes: r.Host trust, exec.Command with interpolated args, os.ReadFile/Remove on
   client paths, http.Get on client URLs, hardcoded credentials near HashPassword/CreateUser.
4. Check rate limiter actually mounted (grep main mux wiring, not just its definition).
5. Deliver report as repo-root markdown MEDIA attachment.
