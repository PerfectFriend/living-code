# Session 2026-08-22 — VPN Config Discovery, Testing & Bridge Audit

## Summary
Comprehensive VPN config discovery from GitHub subscriptions, latency testing, and bridge chain audit for PXNode client-side bridge (VPN1 → VPN2 → Tor).

## GitHub Subscription Sources (Production-Ready)
| Repo | Stars | Update Frequency | URL |
|------|-------|------------------|-----|
| **barry-far/V2ray-Config** | 2,339 | Every 15 min | `https://raw.githubusercontent.com/barry-far/V2ray-Config/main/All_Configs_Sub.txt` |
| | | | `https://raw.githubusercontent.com/barry-far/V2ray-Config/main/All_Configs_base64_Sub.txt` |
| | | | `https://raw.githubusercontent.com/barry-far/V2ray-Config/main/Splitted-By-Protocol/vless.txt` |
| | | | `https://raw.githubusercontent.com/barry-far/V2ray-Config/main/Splitted-By-Protocol/vmess.txt` |
| | | | `https://raw.githubusercontent.com/barry-far/V2ray-Config/main/Splitted-By-Protocol/trojan.txt` |
| | | | `https://raw.githubusercontent.com/barry-far/V2ray-Config/main/Splitted-By-Protocol/ss.txt` |
| | | | `https://raw.githubusercontent.com/barry-far/V2ray-Config/main/Splitted-By-Protocol/ssr.txt` |
| | | | `https://raw.githubusercontent.com/barry-far/V2ray-Config/main/Sub1.txt` ... `Sub15.txt` |
| **Pawdroid/Free-servers** | 18,733 | Every 6 hours | `https://raw.githubusercontent.com/Pawdroid/Free-servers/main/sub` |

## Config Discovery Results
| Protocol | Source | Count |
|----------|--------|-------|
| VLESS | barry-far (Splitted-By-Protocol + All_Configs) | 5,417 |
| VMess | barry-far (Splitted-By-Protocol + All_Configs) | 292 |
| Trojan | barry-far (Splitted-By-Protocol + All_Configs) | 456 |
| Shadowsocks | barry-far (Splitted-By-Protocol + All_Configs) | 631 |
| ShadowsocksR | barry-far (Splitted-By-Protocol) | 625 |
| Hysteria2 | Subscription | 44 |
| Hysteria | Subscription | 67 |
| **Total Unique** | | **6,907** |

**Note**: No public .ovpn (OpenVPN) or .conf (WireGuard) configs found — these are private VPN provider credentials, not published on GitHub.

## Latency Testing (100 Random Sample)
| Metric | Value |
|--------|-------|
| Sample Size | 100 random configs |
| Successful | 77 (77% success rate) |
| Failed | 23 (timeout/connection refused) |
| Protocols Tested | VLESS, VMess, Trojan, Shadowsocks |

### Top 10 Fastest (TCP Latency)
| # | Protocol | Host:Port | Latency |
|---|----------|-----------|---------|
| 1 | VLESS | 104.18.93.249:80 | **2.85ms** |
| 2 | VLESS | 172.66.44.97:443 | **3.00ms** |
| 3 | Trojan | 104.19.229.21:443 | **3.11ms** |
| 4 | VLESS | 104.16.38.60:80 | **3.21ms** |
| 5 | Trojan | 130.250.137.171:443 | **3.27ms** |
| 6 | VLESS | 190.93.247.247:8080 | **3.28ms** |
| 7 | VLESS | 172.66.44.97:443 | **3.32ms** |
| 8 | Trojan | 104.16.72.70:443 | **3.33ms** |
| 9 | VLESS | 104.17.170.132:8880 | **3.40ms** |
| 10 | Trojan | 172.64.152.23:443 | **3.44ms** |

### Best Host Patterns (Cloudflare IP Ranges)
- `104.16.x.x`, `104.17.x.x`, `104.18.x.x`, `104.19.x.x` — Cloudflare CDN, best latency (2-4ms)
- `172.64.x.x`, `172.66.x.x`, `172.67.x.x` — Cloudflare
- `188.114.x.x` — Good backup

## Bridge Chain Audit (VPN1 → VPN2 → Tor)
### Architecture
```
VPN1 (Outer) → VPN2 (Inner) → Tor (Final)
  │                       │                       │
  ▼                       ▼                       ▼
OpenVPN DCO           Xray (VLESS/VMess)     Tor SOCKS 9050
ECDSA P-384, TLS 1.3  SOCKS 10808            Onion Routing
```

### Tor Hidden Services (Restored from Backup)
| Service | Onion Address | Port | Client Config Match |
|---------|---------------|------|---------------------|
| SMP | `7czed3rxeryz4zxlo7wiwgz36yfmdwvu6ylv5wkby3trei3qsuw4lnqd.onion` | 5223 | ✅ |
| XFTP | `fv3pfzxih5sjf33jmusfbskmd2i3lywaaaysh6tijc7df7k6sijq3yyd.onion` | 443 | ✅ |
| Dashboard | `q273p7coau3uvzeddexvdgv6andorfzvplstztheso2qcsj4yqvfzzad.onion` | 8000 | ✅ |
| ICE/TURN | `rigx5uuqk5bgvcikjfbtqenw5qn3fra34nkynrrrfp2sijophhqu4pqd.onion` | 3478 | ✅ |
| Auditor | `aytiwnc5xwrrqnvxduychtzezfq77omtxbje5elmwmwsaa6zmfidtkid.onion` | — | ✅ |

### Key Management Scripts Created
- `scripts/restore-onion-keys.sh` — Auto-restore at boot via systemd
- `scripts/backup-onion-keys.sh` — Manual backup for intentional rotation
- `systemd/paranoidx-restore-onion-keys.service` — Runs before tor-server

## Dashboard & API (27 Endpoints)
| Category | Endpoints |
|----------|-----------|
| Health & Info | `/api/health`, `/api/admin/info`, `/api/logs` |
| Bridge Chain | `/api/bridge/status`, `/api/bridge/chain`, start/stop/start-vpn1/stop-vpn1/start-vpn2/stop-vpn2 |
| Config Mgmt | list(vpn1/vpn2/auto), upload, use, delete, import-url, system, auto, scan, fetch-subs |
| Onion Services | check (5 services), tor/test-client |
| Tor Keys | backup-keys, restore-keys |
| System | restart, wipe, reset, config/system |

### Dashboard Features (43KB SPA)
- **Monitor**: System metrics, bridge chain viz, onion checks, Docker, logs
- **Bridge**: Full chain control, per-layer controls, connectivity tests, quality charts
- **Config**: 5 sub-tabs (VPN1, VPN2, Tor, Auto-Discovery, System/Security)
- Drag&drop file upload, URL import, real-time charts

## Files Modified/Created
| File | Purpose |
|------|---------|
| `scripts/import-vpn1.sh` | Fixed syntax error (`}`→`fi`), added log functions |
| `scripts/import-vpn2.sh` | Added log functions |
| `scripts/bootstrap.sh` | Updated with real GitHub subscription URLs |
| `scripts/restore-onion-keys.sh` | Restore onion keys from backup |
| `scripts/backup-onion-keys.sh` | Backup current keys for rotation |
| `internal/api/bridge_chain.go` | All bridge/chain/config/tor/system handlers |
| `internal/api/api.go` | Route registration (27 endpoints) |
| `internal/api/dashboard.go` | Serve dashboard from filesystem |
| `docker/dashboard.html` | 43KB SPA with 3 tabs |
| `systemd/paranoidx-restore-onion-keys.service` | Auto-restore at boot |

## Backups Created
- `pxnode-client-bridge-20260822-004424.tar.gz` (145 files) — Initial bridge setup
- `pxnode-full-backup-20260822-121821.tar.gz` (489 files) — Full pre-audit state
- `pxnode-final-20260822-123438.tar.gz` (497 files) — Final production state

## Next Steps for Production
```bash
# 1. Install WireGuard tools
sudo apt-get install wireguard-tools

# 2. Import production VPN configs
bash /home/thomas/ParanoidX/scripts/import-vpn1.sh /path/to/prod.ovpn openvpn
bash /home/thomas/ParanoidX/scripts/import-vpn2.sh vless://real-uuid@host:port... vless

# 3. Run bootstrap (fetches subscriptions, tests, selects best)
bash /home/thomas/ParanoidX/scripts/bootstrap.sh

# 4. Verify chain
bash /home/thomas/ParanoidX/scripts/client-bridge.sh test
```

## Evolution Plan (Phases 1-6)
See `references/bridge-chain-dashboard-2026-08-22.md` for full roadmap:
- **Phase 1**: Production hardening (WireGuard, real configs)
- **Phase 2**: Protocol expansion (Hysteria2, Tailscale, AmneziaWG)
- **Phase 3**: Onion Rotation Protocol (secure key distribution)
- **Phase 4**: P2P Over Onion (IPFS, Briar, Jami, Bisq)
- **Phase 5**: Self-Optimization (Config Registry, Auto-Optimizer)
- **Phase 6**: UI/UX (modules, Chart.js, WebSocket)

---

**Status**: 🟢 **OPERATIONAL** — Dashboard & API 100% functional, ready for production configs and Phase 3+ evolution.