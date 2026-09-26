# Audit Checklist — grep patterns per vulnerability class

Run from repo root. Swap `*.go` for the language of the target.

## 1. Missing authentication on sensitive endpoints
```
grep -rn "http.HandleFunc" cmd/ internal/
# then for each registered route, check if handler wraps with:
grep -rn "DenyIfNotLocalOrOnion\|IsLocalOrOnionAccess\|RequireAuth\|authMiddleware" <handler-file>.go
# UNGUARDED = registered in main.go but handler file has no auth call
```
Prioritize: wallet/send, ico/invest, account/create, treasury/*, vault/*.

## 2. Host-header auth bypass
```
grep -rn "r.Host\|Request.Host\|strings.HasSuffix.*onion\|HasSuffix.*local" --include=*.go
```
Flag any middleware that gates on `r.Host` suffix. Must check `r.RemoteAddr` IP instead.

## 3. Missing signature / integrity verification on state-changing ops
```
grep -rn "Transfer\|Mint\|Withdraw\|Send" --include=*.go | grep -i "func"
# For each, confirm a Verify* / Sign* / HMAC check runs BEFORE the mutation.
grep -rn "VerifySignedTx\|ed25519.Verify\|hmac\|Verify" --include=*.go
```

## 4. SQL injection
```
grep -rn 'db.Exec(\|db.Query(\|Raw(' --include=*.go
# OK if parameterized with ? / $1. FAIL if string-concatenated with user input.
```

## 5. Path traversal in file handlers
```
grep -rn "filepath.Join.*r.URL\|os.Open.*FormValue\|ServeFile" --include=*.go
# Confirm filepath.Base() / validated prefix before join.
```

## 6. Rate-limit trust of X-Forwarded-For
```
grep -rn "X-Forwarded-For\|ClientIP\|RemoteAddr" --include=*.go
# Flag if XFF used for rate-limit key without trusted-proxy allowlist.
```

## 7. Default / hardcoded credentials
```
grep -rn '"123456"\|"password"\|"admin"\|DefaultCode\|default.*code' --include=*.go
```

## 8. Embedded assets missing from git
```
grep -rn '//go:embed' --include=*.go
# For each embedded file, confirm it exists in repo (git ls-files). Build breaks on clean clone otherwise.
```

## 9. Race conditions / shared mutable state
```
grep -rn "map\[" --include=*.go  | grep -v "sync"
# Check for mutex/RWMutex around maps written concurrently.
```

## 10. Panic / os.Exit in library code
```
grep -rn "panic(\|os.Exit" --include=*.go
```

## 11. Private keys / key material on disk vs git
```
git ls-files | grep -iE "key|pem|jks|keystore"   # committed = CRITICAL, remove + rotate
find . -name "*.pem" -o -name "*.key" | head     # on-disk only → still needs .gitignore BEFORE first push
```
Check branch status too (`git status` — "ahead of origin by N commits"): unpushed commits mean a tracked secret ships with the next push. Recommend .gitignore + first-run key generation + rotation doc.

## 11b. Java/Spring Security presence check (CRITICAL when missing)
```
grep -rn "SecurityFilterChain\|@EnableWebSecurity\|WebSecurityConfigurerAdapter\|@PreAuthorize" --include=*.java .
# Zero hits on a repo with @PostMapping / @DeleteMapping / @PutMapping = CRITICAL open API.
# Then verify bind address:
grep -rn "server.address\|server.port" --include=*.yaml --include=*.yml --include=*.properties .
# Missing server.address on Spring Boot 2.7+ = binds 0.0.0.0 → open to LAN/WAN.
```

## 12. Login endpoint abuse surface
```
grep -rn -A5 "def login\|HandleFunc.*login" --include=*.py | head   # lockout/backoff present?
grep -rni "slowapi\|limiter\|lockout\|backoff" app/                 # zero hits = unlimited brute force
```
Also check datetime hygiene: mixed `datetime.utcnow()` (naive) and `datetime.now(timezone.utc)` in the same auth code — expiry comparisons will eventually misfire. And confirm logout/revoke-all exists: refresh-rotation without user-revocable sessions leaves stolen refresh tokens valid until natural expiry.
```

