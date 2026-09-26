# PXNode Security Hardening — Kurilka P1/P3/P5 (2026-08-26)

Applied in commit b00425c after Полибот audit. All three live in one commit
message for cross-reference.

## P1 — JWT default eliminated, fail-closed at boot

`internal/config/config.go` (legacy `Load()`, still used by some subsystems):

```go
Auth: AuthConfig{
    JWTSecret: "",        // empty — must be provided by loaded config.json
    ...
}
...
if cfg.Auth.JWTSecret == "" || cfg.Auth.JWTSecret == "change-me-in-production" {
    log.Printf("[config] FATAL: auth.jwt_secret not set in %s", configPath)
    os.Exit(1)
}
```

Rule: **no boring-string JWT defaults anywhere**. Two config files exist
(config.go legacy + node_config.go current-with-validation). When touching
auth, grep for both. `node_config.go:565` already validates; the legacy one
did not — that was the hole. Any config that still exists in tree needs the
same guard even if you think it's unused — someone will wire it later.

Mirror pattern for any "default credentials" field: empty + fatal-on-empty,
never a guessable placeholder. Example candidates: PIN_DEFAULT, TOKENS_DEV,
any key with a comment "for testing only".

## P3 — exec.Command with timeout + explicit Wait (zombie lesson applied)

Bad (found in appstore/store.go):
```go
cmd := exec.Command("go", "build", "-o", binPath, srcPath)
output, err := cmd.CombinedOutput()   // goroutine leaks if build hangs
```

Good:
```go
ctx, cancel := context.WithTimeout(context.Background(), 5*time.Minute)
defer cancel()
cmd := exec.CommandContext(ctx, "go", "build", "-o", binPath, srcPath)
cmd.Dir = installPath
var outBuf bytes.Buffer
cmd.Stdout, cmd.Stderr = &outBuf, &outBuf
if err := cmd.Start(); err != nil { return fmt.Errorf(...) }
err := cmd.Wait()                   // explicit reap — no zombies
if ctx.Err() == context.DeadlineExceeded { return fmt.Errorf("timeout: %s", outBuf.String()) }
```

Rule: **any exec.Command on a long-running or untrusted process uses
CommandContext(5min) + Start() + Wait()**, never CombinedOutput alone.
Lesson from vpnchain zombierefactor (see memory `PXNode augmented 2026-08-24`).
Zombies on this host accumulated at ~75/hour until the fix.

Process-manager code in `internal/appstore/process_manager.go` already used
CommandContext — the fix is extending the same pattern to the build-time
command.

## P5 — Bootstrapping test coverage for a test-less package

`internal/auth` had zero tests. Added 6 in `internal/auth/auth_test.go`:

1. `TestPassword_Roundtrip` — bcrypt hash + check (right + wrong passwords)
2. `TestPassword_DifferentSalt` — same password twice → different hashes
3. `TestJWT_GenerateParse_Roundtrip` — build pair, parse access, wrong-secret rejects
4. `TestJWT_Expired` — negative TTL token is rejected
5. `TestLoginBackoff_BlocksAfterThreshold` — sqlite :memory: store,
   `RecordFailedAttempt` loop until `locked=true`, `RecordSuccess` unblocks
6. `TestGetClientIP_RespectsXForwarded` — stub with `*http.Request`

Pattern to copy for other bare packages (crypto next, then transport/tor,
simplex):
- One `_test.go` per package, in-memory drivers (`:memory:` sqlite), no
  network, no files on disk.
- Target the SAFETY-critical surface first: password check, JWT parse, backoff
  lock/unlock. Auth first, then key/seed handling, then protocol framing.
- A passing test is a promise; if it fails after the change, the change is
  what needs fixing — don't silence the test.

Verification gate before commit (same as always):
```bash
go build ./... && go vet ./... && go test ./internal/auth/ ./internal/config/ ./internal/appstore/
# then full: go test ./... — expect +1 package green vs main
```
