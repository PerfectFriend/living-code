# PXNode: Onion-Key Persistence & Workspace Layout (verified 2026-08-24)

## IRREVOCABLE RULE (owner decision)
Never generate or rotate onion hidden-service keys without explicit owner command.
Operator has NO channel to push new .onion addresses to clients; clients may be
offline for days/weeks → address change = permanently lost client.
Full policy lives in repo: `docs/ONION-KEYS-POLICY.md`.

## Key persistence mechanics (verified working)
1. Live services run via torrc `HiddenServiceDir` — Tor itself reloads
   `hs_ed25519_secret_key` from `<dataDir>/tor/hidden_services/<svc>/` on every
   restart. Address is byte-stable. Do NOT "fix" this by switching to control-port.
2. Backup copy: `~/.local/share/ParanoidX/tor-keys-backup/<svc>/` (same 3 files:
   hostname, hs_ed25519_public_key, hs_ed25519_secret_key).
   API: POST `/api/tor/backup-keys`, POST `/api/tor/restore-keys`
   (internal/api/bridge_chain.go backupOnionKeys/restoreOnionKeys).
3. Dynamic tunnels (`internal/transport/tor/tor.go` addOnionService):
   MUST reuse saved private_key when present — send
   `ADD_ONION ED25519-V3:<blob> ...`, never bare `ADD_ONION NEW:BEST` for an
   existing service. NEW:BEST only for brand-new services.

## Verification recipe (before touching tor code)
```bash
diff ~/.local/share/ParanoidX/tor-keys-backup/smp/hostname \
     ~/.local/share/ParanoidX/tor/hidden_services/smp/hostname  # must be identical
```

## Future rotation design (PAUSED — do not implement)
Blocked problem: guaranteed config delivery to offline clients.
Candidate directions: dual-onion overlap window, SimpleX notify channel with
delivery ACK, multi-address pinning. Owner must approve any design first.

## Workspace layout (consolidated 2026-08-24)
- Server code of record: `/home/thomas/XAudit/PXNode` (git)
- `/home/thomas/ParanoidX`: LIVE production node with real clients — never edit,
  never mark archived
- Android monorepo: `/home/thomas/XAudit/ParanoidStack` (has keyboard-ime with a
  working InputMethodService `ParanoidMatrixIME.kt` — reuse, don't rewrite)

## De-hardcode rule
All runtime paths derive from DataDir / env (`PX_DOCKER_DIR`), never
`/home/thomas/...`. Grep check before commit:
`grep -rn "home/thomas" --include="*.go" . | grep -v ".git"` → expect 0.