# PXNode Audit Chain (A5/A6) — Reference

Verified live 2026-08-24 on torquemada.

## Components (all under /home/thomas/ParanoidX unless noted)
- `internal/audit/audit.go` — Journal (append-only, hash-chained, JSONL), Keypair (Ed25519, files at `$DATA_DIR/audit/audit_key.ed25519` + `audit_pub.ed25519`). **Ring rotation**: `journal.SetMaxAge(30*24h)` + `trimLocked()` runs after every Append — drops whole-record prefix older than maxAge. Loading chain that starts mid-stream is expected post-rotation; first record's PrevHash points outside the kept range (this is NORMAL, not corruption).
- `internal/audit/identity.go` — SignIdentity, VerifyIdentity, PackageIdentity (pxaudit-1 bundle), SnapshotPayload (version+uptime+config_sha256+onions), SortedOnionLines.
- `internal/audit/heartbeat.go` — HeartbeatLoop: ticks every 5min, calls heartbeat() which:
  1. snapshots {kind, time, pub, version, uptime_s, health, procs_up, procs_total, cpu, mem}
  2. appends `kind=heartbeat` with the JSON snapshot as message → Journal
  3. signRecord(): appends `kind=sig` sidecar {for_seq, sig(b64), pub}
  4. VerifyHeartbeats() — public; runs VerifyChain + counts heartbeat/sig records + extracts last_health
- `internal/audit/http.go` — mux endpoints:
  - GET  /api/audit/pubkey   → {pub_hex, pubkey_file}
  - GET  /api/audit/identity → signed SnapshotPayload
  - GET  /api/audit/journal  → last N records + verify_error
  - GET  /api/audit/package  → full .pxaudit bundle
  - POST /api/audit/challenge → body `{"nonce":"..."}`, returns SignIdentity({nonce, time, pub, version, onion_sorted})
  - GET  /api/audit/verify   → A5 lightweight report (chain_ok, heartbeat_n, sig_n, total_records, last_heartbeat_time, last_health, pub_hex)
- `cmd/ParanoidX/main.go` — `go auditSrv.HeartbeatLoop(nil)` after auditSrv built. **Pass nil** — HeartbeatLoop uses server's own statusFn (or :8000 fallback internally).

## Canonical JSON parity (Go ↔ Python)
Signatures are over `canonicalJSON(payload)` — Go impl: sort keys, no whitespace, ints unquoted, floats normalized (`%d` if integral else `%g`), strings via encoding/json escape. The Python `px-auditor` reproduces with a custom encoder — naive `json.dumps(sort_keys=True)` FAILS on floats/ints mix. Working impl lives in `tools/px-auditor::canonical_json`.

## px-auditor (A6) — /home/thomas/ParanoidX/tools/px-auditor
- Python 3 + `pynacl` (pip install --user --break-system-packages pynacl).
- Steps: POST /api/audit/challenge (verify nonce echo + Ed25519 sig) → GET /api/audit/verify (chain_ok, heartbeat_n > 0, last heartbeat age < 11min) → pubkey_consistency cross-check.
- Exit 0 = pass, 1 = fail, 3 = missing dep. Use `--quiet` in watchdog cron, `--json` for piping, default human-readable otherwise.

## Monitor integration
- New Notebook tab `tab_audit` labeled 🔏 Audit, built by `_render_tab_audit()` between _render_tab_paranoidx and the logs render.
- Field `self.audit` (init={} in __init__), populated in the 120s poll from `fetch_json("/api/audit/verify")` under the same `with self.lock:` block as sys/chat/etc.
- Renders: chain integrity icon + error, record counts, last heartbeat time/health, pubkey short-form, onion endpoints (read via existing _onion_services).
- Pre-restart: syntax-check `python3 -c "import ast; ast.parse(open('/home/thomas/bin/node-monitor.py').read())"` before `systemctl --user restart ParanoidX-node-monitor.service`.

## Debugging tips
- Audit journal lives at `$DATA_DIR/audit/audit_journal.jsonl` — tail + json.loads per line shows seq/kind/hash/message.
- A `kind=sig` record references its heartbeat via `for_seq` — verifies pairing when auditing by hand.
- If `/api/audit/challenge` returns `method` → you're GETting; must POST with `{"nonce":...}` JSON body.
- All audit endpoints except pubkey/identity are loopback-exempt; monitor's existing JWT middleware applies when fetched through fetch_json.
