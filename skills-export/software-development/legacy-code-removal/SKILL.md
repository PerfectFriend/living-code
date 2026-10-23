---
name: legacy-code-removal
category: software-development
description: Use when excising deprecated project traces from a codebase.
---

# Legacy Code Removal

Systematic workflow for removing all traces of a deprecated project from a codebase while preserving the active system's functionality.

## Workflow

### 1. Inventory & Audit
```bash
grep -rn -i "legacy-project-name\|legacy_terms" --include="*.go" --include="*.js" --include="*.html" --include="*.json" --include="*.sh" --include="*.md" --include="*.txt" | grep -v "_test.go" | grep -v "wordlist.go" | grep -v ".git"
```

### 2. Categorize References
- **Code logic** (Go/JS/TS): Rename types, functions, variables
- **Config/Paths** (YAML/JSON/TOML/sh): Update paths, service names, env vars
- **Documentation** (MD/HTML): Update or remove
- **Generated/External** (wordlist.go, vendored deps): Skip (standard/upstream)
- **Tests**: Update expectations, remove legacy-only tests

### 3. Systematic Renaming Priority
1. **Core identifiers**: Types, structs, functions, constants
2. **Paths & URLs**: Data dirs, service names, API routes
3. **Config keys**: Env vars, config files, service names
4. **UI strings**: Nav items, page titles, button labels
5. **Docs/Comments**: Update or remove
6. **Systemd/Docker**: Service files, compose, startup scripts

### 4. Renaming Patterns
```bash
# Go: types, vars, funcs
sed -i 's/LegacyType/NewType/g' *.go
sed -i 's/legacyVar/newVar/g' *.go

# Paths: data dirs, configs
sed -i 's|~/.local/share/legacy|~/.local/share/new|g' *.go *.sh

# Systemd: service names
sed -i 's/legacy-service/new-service/g' *.service *.sh

# Docker: paths, service names
sed -i 's|/home/user/legacy|/home/user/new|g' docker/startup.sh
```

### 5. Special Cases
- **Wordlists/Standards** (BIP39, etc.): Never modify
- **Protocol names** (SimpleX, Tor, etc.): Keep - these are standards
- **Feature flags** (royal.enabled): Keep if still relevant to active system
- **External deps**: Check if still needed

### 5b. Confirm "dead" before deleting — the grep trap

A module path that fails to resolve is not proof the module is unused. Before
removing anything, check all four:

1. **Package vs. module**: `ls the_dir/` — is `cameras.py` a file or a package
   with its own `__init__.py` and submodules? A failed `ls cameras.py` says
   nothing if `cameras/` exists.
2. **Actually importable**: `PYTHONPATH=. python -c 'import pkg.sub'` succeeds?
   If it imports, working code still depends on it.
3. **Who references it**: grep the whole repo *excluding* backup/ and
   `__pycache__`. Archived copies in `backup/2026*/` inflate hit counts and
   hide the real callers.
4. **What consumes its side effects**: a watchdog polling a status file that
   no writer produces is dead even though it imports cleanly. Dead means
   "nothing drives it", not "it fails to import".

Corollary: dead *branches* in a launcher or config can be removed cheaply;
a dead *package* cannot be removed on a grep. Removing the branch stops the
foot-gun; removing the package needs someone to have read it.

### 6. Verification Loop
```bash
go build ./...
go test ./internal/...
grep -rn "legacy-term" --include="*.go" --include="*.sh"
```

### 6. Cleanup
- Remove legacy-only files (wallet.go, economy.go, etc.)
- Update README.md to reflect current architecture
- Update systemd service files with new names/paths
- Update backup/restore scripts

## Pitfalls
- **Don't break tests**: Update test expectations before removing code
- **Don't remove protocol names**: SimpleX, Tor, WireGuard are standards, not legacy
- **Don't touch wordlists**: BIP39, SLIP39, etc. are upstream standards
- **Don't rename feature flags** that are still used (e.g., royal.enabled for node governance)
- **Verify systemd services**: Old names must be disabled/removed, new ones enabled
- **Check generated files**: client-connection-info.txt, addresses.json - update templates

## Example: This Session
Removed "Island/Isle" (Saint Mary Liberty Island) legacy from PXNode:
- `simplex-chat-island` → `simplex-chat-pxnode`
- `island-bot` → `pxnode-bot`
- `simplex-node-*` systemd → `px-node-*`
- `accounts` table → `key_identities`
- `Account` struct → `KeyIdentity`
- Removed: `wallet.go`, `accounts.go`, `taler.go`, `chat_store.go`, `vault.go`, `persist.go`, `migrate.go`, `stations.go`, `crypto.go`
- Removed economy/wallet UI routes
- Kept: SimpleX protocol (transport), Tor, VPN, royal.enabled (governance flag)