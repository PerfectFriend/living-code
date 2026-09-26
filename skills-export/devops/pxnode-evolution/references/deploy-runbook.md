# PXNode Deploy Runbook — copy-paste sequence

Production: systemd **user** unit `~/.config/systemd/user/ParanoidX.service`
→ `/home/thomas/bin/ParanoidX`, datadir `~/.local/share/ParanoidX`, port 8000.

## Standard deploy

```bash
cd /home/thomas/ParanoidX
go build -o /tmp/pxnew ./cmd/ParanoidX
mv -f ParanoidX ParanoidX.prev
mv /tmp/pxnew ParanoidX

cat ParanoidX > /home/thomas/bin/ParanoidX.tmp
mv -f /home/thomas/bin/ParanoidX.tmp /home/thomas/bin/ParanoidX
chmod +x /home/thomas/bin/ParanoidX     # CRITICAL: mv loses exec bit -> 203/EXEC crash loop

PID=$(pgrep -f "ParanoidX -listen" | head -1)
kill $PID
sleep 12                                 # systemd Restart=always restarts new binary
systemctl --user is-active ParanoidX.service
curl -s http://127.0.0.1:8000/api/health
```

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `invalid credentials` on known-good login | stale `bin/ParanoidX` with wrong datadir (simplex-node) holds :8000 | check `ps aux \| grep ParanoidX` for datadir; kill it; start correct unit |
| unit stuck `activating`, journal shows 203/EXEC "Permission denied" | exec bit lost after mv | `chmod +x /home/thomas/bin/ParanoidX` |
| cp fails "Text file busy" | target running | always `cat > tmp && mv -f` |
| port 8000 conflict | manual ./ParanoidX alongside systemd unit | kill manual process; only the unit should run |

## Headless dashboard verification harness (Node)

Requirements learned the hard way:
- mock `createElement` must simulate textContent→innerHTML escaping, else every `esc()` returns '' and checks falsely fail;
- mock elements need `insertAdjacentHTML` (self-check and monitor pages use it);
- strip the auto-init block with a regex replace before eval;
- login via real POST /api/auth/login, set `D.token`;
- call `D.load(page)` per page inside Promise.race with a timeout.

Pages sweep list (18): dashboard, monitor, protocols, transport, onion, bridge,
bridge-control, logs, metrics, invites, users, audit, settings, network, config,
vpn1, vpn2, system-config.

## API quick reference (added this cycle)

- GET  /api/system/status      — processes+ports+bridge+onion+resources+ranking+alerts+failover (loopback exempt)
- GET  /api/wizard/status     — first-run setup progress
- GET  /api/system/supervisor — auto-restart config; POST {name,auto_restart} or {name,force_restart}
- POST /api/config/test       — real probe of one config
- POST /api/config/test-all   — sequential test of all, purge dead, save ranking
- GET  /api/config/ranking    — live servers sorted best-first
- POST /api/config/auto       — save subscriptions/watch_dir; GET returns them
- POST /api/config/fetch-subs — fetch all subscriptions now
- GET  /api/protocols         — registry listing; POST .../{name}/install; POST start/stop

## Known live-server facts (2026-08-24)

- Free barry-far vless/vmess/trojan pools are mostly dead; shadowsocks pool works (~120ms ping).
- Ranking after full purge: 5 live configs. Ranking file: client-bridge/ranking.json.
- vpn2_config stores the PATH of the active config file.
- Port 10808 (VPN2 Xray SOCKS) not listening unless tunnel started — expected in failover checks.
