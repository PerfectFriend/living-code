---
name: pxnode-evolution
description: "Use for PXNode/ParanoidX node, dashboard, deploy work."
version: 1.0.0
---

# PXNode Evolution — deploy, dashboard, protocols

Class-level playbook for evolving the PXNode (ParanoidX) Go node + vanilla-JS dashboard.
Repo: `/home/thomas/ParanoidX`. Plans live in `docs/EVOLUTION-PLAN-RC.md` and `docs/PROTOCOL-ROADMAP.md`.

## Deploy (the ONLY safe path)

Production runs via systemd **user** unit `~/.config/systemd/user/ParanoidX.service`
→ binary `/home/thomas/bin/ParanoidX`, datadir `~/.local/share/ParanoidX`, port 8000.

```
cd /home/thomas/ParanoidX
go build -o /tmp/pxnew ./cmd/ParanoidX
mv -f ParanoidX ParanoidX.prev   # keep repo copy
mv /tmp/pxnew ParanoidX
cat ParanoidX > /home/thomas/bin/ParanoidX.tmp
mv -f /home/thomas/bin/ParanoidX.tmp /home/thomas/bin/ParanoidX
chmod +x /home/thomas/bin/ParanoidX   # mv from /tmp loses exec bit!
PID=$(pgrep -f "ParanoidX -listen" | head -1); kill $PID; sleep 12  # systemd Restart=always brings new one
curl -s http://127.0.0.1:8000/api/health
```

### Deploy pitfalls (all bitten us)
- `cp` to a running binary fails with **"Text file busy"** — always use `cat > tmp && mv -f`.
- `mv` from /tmp drops the exec bit → unit enters 203/EXEC crash-loop; fix with `chmod +x`.
- A stale `/home/thomas/bin/ParanoidX` with **wrong datadir** (`simplex-node`) can silently hold :8000 and answer logins with `invalid credentials`. Symptom: valid password suddenly rejected → check `ps aux | grep ParanoidX` for datadir.
- Never run a manual `./ParanoidX -listen` alongside the unit — port conflict.
- `.gitignore` patterns like bare `ParanoidX` also ignore `cmd/ParanoidX/` — anchor binary ignores with leading `/`.

## Verification harness (dashboard)

The main.js renders into `document.querySelector('#main')`. Test all pages headless
with a Node script that mocks `document/window/fetch`:
- mock `createElement` must simulate `textContent → innerHTML` escaping or every
  `esc()` returns empty and checks falsely fail;
- mock elements need `insertAdjacentHTML`;
- strip auto-init via regex replace, then call `D.load(page)` per page;
- login first via real POST `/api/auth/login`, pass token as `D.token`.
See commit history 2026-08-24 for the working harness pattern.

## Architecture decisions (keep following these)

- **Protocol registry**: `internal/protocols` — every VPN/proxy protocol implements
  `Protocol` (Name/Category/Binaries/InstallScript/Start/Stop/Status/Test). New
  protocols register in `init()`, get dashboard lifecycle for free. Note `Stop` takes
  `(ctx, ref)` — it needs the config path to pkill precisely.
- **Config testing**: `internal/api/config_testing.go` (NOT `_test.go` — Go treats
  that suffix as a test file and excludes it from build!). xray-family configs are probed
  by starting a temp xray with local SOCKS inbound; hysteria2 via its own binary;
  openvpn/wg via endpoint dial.
- **Failover**: `internal/api/failover.go` probes active vpn2 config every 2m;
  `vpn2_config` stores the PATH of the active config file (not its contents) — read
  that file before probing.
- **Supervisor**: `GetSupervisor().Start()` in main.go; watchdog restarts dead
  processes, alerts land in `/api/system/status`.
- **Single version source**: `internal/common/version.go`; never hardcode version
  strings elsewhere.

## Legacy purge checklist (Isle/Royal/simplex-node remnants)

Sweep: `grep -rn -iE "остров|святой марии|king.s decree|treasury|simplex-node|silver_price|banknote|passport" --include="*.go"` (exclude `bip39/wordlist.go` — standard BIP39 dictionary).
Rules found effective:
- Neutralize user-visible strings ("Остров Святой Марии" → PXNode-neutral text),
  keep API kinds stable where possible.
- Rename dead-code methods together with their tests (`CheckTreasuryTier` +
  `TestCheckTreasuryTier*`) or tests break.
- `scripts/install-services.sh` references to `simplex-node*.service` are
  intentional legacy-cleanup (disable/rm old units) — do not remove them.

## First-run / auth

- Admin password is generated randomly on first run (audit S1 fix) — saved to
  `$DATA_DIR/.admin_password` (0600) and printed to journal. No hardcoded passwords.
- `scripts/install.sh` = one-command deploy (build + unit + first-run + prints creds).
