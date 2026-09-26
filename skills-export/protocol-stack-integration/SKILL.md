---
name: protocol-stack-integration
description: Native multi-protocol stack integration with bootstrap, config registry, and continuous optimization
category: networking
---

# Protocol Stack Integration — Native Multi-Protocol Stack

**Trigger:** `Use when integrating multiple network protocols (WireGuard, OpenVPN, Hysteria2, Tailscale, etc.) into a single native stack with auto-bootstrap, config registry, and continuous optimization.`

**Target user:** Projects that need a self-configuring, self-optimizing networking stack with support for heterogeneous protocols, native kernel acceleration, and persistent config intelligence.

---

## 1. Overview

This skill covers the pattern for building a maximum-paranoid, self-configuring networking stack that integrates multiple transport protocols under a single management plane. The pattern was developed for PXNode/ParanoidX but generalizes to any project requiring:

- Native protocol support (kernel userspace where possible)
- Auto-bootstrap on first run (key/cert generation, config creation)
- Config registry with success-rate scoring and lifecycle management
- Continuous optimization loop (parallel testing, ranking, promotion/demotion)
- Subscription intelligence (V2rayNG format, GitHub auto-discovery)

**DO NOT use** this skill if:
- The project already has a working Docker-based VPN stack (consider removing Docker xray first, see VMess port conflict pattern)
- The project requires only a single protocol (simpler patterns apply)
- Kernel module restrictions prevent native protocol support

---

## 2. Core Patterns

### 2.1 Native Protocol Consolidation

Replace Docker-based protocol instances with native in-process implementations where possible. This eliminates port conflicts and reduces resource overhead.

**Pattern:** Single native process (Xray core) handles all protocols via inbound listeners instead of separate Docker containers.

**Anti-pattern:** Multiple Docker containers each binding to adjacent ports (e.g., VMess 10812 + VLESS 10813 + Docker xray 10808-10813 → port conflicts).

**Fix:** Consolidate into single native process, move conflicting ports (VMess 10812 → 10814).

### 2.2 Bootstrap Auto-Config

First-run detection and automatic generation of all keys, certs, and protocol configs.

**Steps:**
1. Detect hardware/kernel features (wireguard module, AES-NI, CPU features)
2. Generate cryptographic material:
   - X25519 keys (VLESS Reality)
   - WireGuard key pair (priv/pub/preshared)
   - ECDSA P-384 certs (OpenVPN, TLS)
   - Hysteria2 self-signed cert
3. Generate protocol configs (Xray, WireGuard, OpenVPN, Hysteria2)
4. Generate client config files (JSON, .ovpn, .conf, wg-quick)
5. Write systemd user services for all protocols
6. Start services, register health endpoints
7. Begin optimization loop

**Verification:** All services start; config files are valid; health endpoints respond.

### 2.3 Config Registry (SQLite + Scoring)

Persistent registry that tracks all protocol configs, their metrics, and lifecycle state.

**Schema (configs.db):**
```sql
CREATE TABLE config_registry (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  protocol TEXT NOT NULL,
  config_hash TEXT UNIQUE NOT NULL,
  config_json TEXT NOT NULL,
  source TEXT,
  success_rate REAL DEFAULT 0,
  avg_latency_ms INTEGER,
  bandwidth_mbps REAL,
  last_tested INTEGER,
  test_count INTEGER DEFAULT 0,
  is_active BOOLEAN DEFAULT 1,
  created_at INTEGER DEFAULT (strftime('%s','now')),
  updated_at INTEGER DEFAULT (strftime('%s','now'))
);
CREATE INDEX idx_protocol_active ON config_registry(protocol, is_active);
CREATE INDEX idx_success_rate ON config_registry(success_rate DESC);
```

**Scoring algorithm:**
```
Score = w1*(1/latency_p99) + w2*bandwidth + w3*success_rate + w4*stability
where stability = 1.0 - (latency_variance / latency_mean)
Weights default: w1=0.4, w2=0.3, w3=0.2, w4=0.1 (tune per project)
```

**Lifecycle states:**
```
NEW → TESTING → ACTIVE → PRIMARY → DEGRADED → ARCHIVED
  │         │        │         │          │
  │         │        │         │          └─ 0% success after 7 days
  │         │        │         └─ failure_rate > 50%
  │         │        └─ success_rate > 80% (over 10 tests)
  │         └─ initial test pass (first successful test)
  └─ added to registry after bootstrap
```

### 2.4 Continuous Optimization Loop

Periodic (5 min default) testing and re-ranking of all active configs.

**Steps:**
1. Fetch all active configs from registry (limited to 20 most recent)
2. Test each config in parallel (max 10 concurrent, 10s timeout per test)
3. Extract metrics: success, p99 latency, bandwidth
4. Update registry: success_rate, avg_latency_ms, bandwidth_mbps, last_tested, test_count
5. Re-rank by score, promote top 3 to PRIMARY, demote failing to DEGRADED
6. Archive configs with 0% success_rate for 7+ days
7. If auto-update subscriptions enabled: fetch, parse, test, add to registry
8. Save updated registry, restart services with new primary configs

**Verification:** All configs re-tested; registry updated; top configs promoted; failing configs demoted/archived.

### 2.5 Subscription Intelligence

Auto-discovery and parsing of V2rayNG-compatible subscriptions.

**Supported formats:**
- `vmess://...` base64-encoded VMess config
- `vless://...` base64-encoded VLESS config
- `ss://...` base64-encoded Shadowsocks config
- `trojan://...` base64-encoded Trojan config
- `wireguard://...` WireGuard peer config
- `hy2://...` Hysteria2 config

**GitHub auto-discovery:**
```go
func DiscoverSubscriptions() []string {
  // GitHub API: search topics "v2ray-subscription", "clash-config", "xray-config"
  // Filter: stars > 100, updated < 30 days
  // Return raw.githubusercontent.com URLs for raw file fetching
}
```

**Auto-update cycle:**
- Interval: 60 minutes (configurable, minimum 15 min)
- Force reschedule on manual refresh
- Auto-test after each update
- Auto-remove invalid configs after test
- Auto-sort registry after test

---

## 3. Implementation Files

### scripts/ directory (statically re-runnable actions):

- `setup-native-xray.sh` — Unified native Xray config generator (all protocols)
- `setup-wireguard.sh` — Native WireGuard (kernel + userspace fallback)
- `setup-openvpn.sh` — OpenVPN with DCO (ECDSA P-384, TLS 1.3)
- `setup-hysteria2.sh` — Hysteria2 server (QUIC, censorship-resistant)
- `setup-tailscale.sh` — Tailscale with DERP relay + ACL
- `optimizer.sh` — Continuous config tester + ranker + registry writer
- `bootstrap.sh` — First-run auto-detect + keygen + config gen

### references/ directory (session-specific detail & knowledge bank):

- `references/xray-port-conflict.md` — VMess 10812 vs Docker xray 10808-10813 conflict resolution
- `references/config-registry-schema.md` — SQLite schema + scoring algorithm details
- `references/bootstrap-flow.md` — First-run bootstrap step-by-step
- `references/optimizer-loop.md` — Continuous optimization cycle details

### templates/ directory (starter files meant to be copied and modified):

- `templates/xray-config.json` — Blank Xray config with all inbounds (port placeholders)
- `templates/wg0.conf` — Blank WireGuard interface config
- `templates/openvpn-server.conf` — Blank OpenVPN server config with DCO placeholders
- `templates/hysteria2-config.json` — Blank Hysteria2 config

---

## 4. Pitfalls & Gotchas

| Pitfall | Description | Fix |
|---------|-------------|-----|
| **Port conflict between native and Docker** | VMess 10812 conflicts with Docker xray 10808-10813 | Move VMess to 10814+; remove Docker xray entirely |
| **Kernel module not loaded** | WireGuard requires `modprobe wireguard` | Add `modprobe wireguard` to startup; userspace fallback: wireguard-go |
| **TLS cert validity** | OpenVPN/Xray certs must have correct CN/SNI | Generate with `openssl req -x509 -newkey rsa:2048 -nodes -keyout key.pem -out cert.pem -days 365 -subj "/CN=hostname"` |
| **Reality shortId collision** | VLESS Reality shortIds must be unique per server | Use `openssl rand -hex 8` for each server; store in config registry |
| **DCO not available** | OpenVPN DCO requires `/dev/dco` kernel support | Fall back to standard mode; DCO is performance optimization, not required |
| **Subscription format drift** | V2rayNG subscription format changes between versions | Parse with version-tolerant logic; fallback to manual config import |
| **Optimizer test timeout** | 10s timeout may be too short for slow links | Configure timeout per project; longer tests go to DEGRADED, not archived |
| **Registry corruption** | SQLite edge cases (concurrent writes, power loss) | Use WAL mode; backup registry weekly; test restore procedure |

---

## 5. Verification Checklist

**Bootstrap verification:**
- [ ] `setup-native-xray.sh` runs without error
- [ ] All config files generated in `~/.local/share/ParanoidX/xray/`
- [ ] Client configs valid (test with `xray test -c config.json`)
- [ ] systemd services created: `paranoidx-xray.service`, `paranoidx-wireguard.service`, etc.
- [ ] All services: `systemctl --user start paranoidx-*.service` succeeds
- [ ] Health endpoints respond: `curl 127.0.0.1:10810` (SOCKS), `curl 127.0.0.1:10813` (VLESS)

**Optimizer verification:**
- [ ] `optimizer.sh` runs and tests all active configs
- [ ] Registry updated with new success_rate values
- [ ] Top 3 configs promoted to PRIMARY status
- [ ] Failing configs demoted to DEGRADED or ARCHIVED
- [ ] New subscriptions (if enabled) added and tested

**Security verification:**
- [ ] No protocols running with `auth: default` (use `noauth` or `static`)
- [ ] TLS 1.3 minimum across all TLS-enabled protocols
- [ ] Process isolation active (NoNewPrivileges, ProtectSystem, etc.)
- [ ] Kernel hardening sysctl applied (rp_filter, accept_source_route, syncookies)

---

## 6. Adaptation Notes

**For SuperGuard (API/backend focus):**
- The bootstrap pattern adapts: replace protocol configs with API client creds
- Config registry tracks API key rotation schedules
- Optimizer tests endpoint latency/health instead of network throughput
- Keep native protocol layer for upstream connectivity (WireGuard tunnel to edge nodes)

**For purely CLI/projects:**
- Omit systemd service generation
- Omit client config file generation
- Focus on registry + optimizer for internal tooling

**For multi-tenant hosting:**
- Add tenant isolation to registry (per-tenant config_hash space)
- Add resource quotas per config (max bandwidth, max concurrent connections)
- Add audit logging for config changes

---

## 7. Dependencies

- `xray` binary (compiled with all protocol support)
- `wg` (WireGuard CLI) / `wireguard-go` (userspace fallback)
- `openvpn` (with DCO kernel module or standard mode)
- `hysteria2` binary
- `tailscale` binary
- `sqlite3` command line
- `openssl` for cert/key generation
- `systemd` user session (for service management)
- `curl` / `wget` for subscription fetching