# PXNode Dashboard — subscriptions & VPN configs (validated 2026-08-24)

Session-proven patterns for the config/subscription subsystem of the ParanoidX dashboard
(`/home/thomas/ParanoidX`, Go node at `http://127.0.0.1:8000`, commit `ac2ab08`).

## Storage & API

- Subscriptions live in `~/.local/share/ParanoidX/auto-config.json`:
  `{"watch_dir": "...", "subscriptions": ["url1", ...]}`
- `/api/config/auto`: **GET** reads settings, **POST** `{watch_dir, subscriptions[]}` saves.
  (GET was added in ac2ab08 — before that the dashboard had no way to display subs.)
- `/api/config/fetch-subs` (POST): async fetch+import; page should re-load after ~6 s.
- `/api/config/list?vpn=all`: scans `~/.local/share/ParanoidX/client-bridge/{vpn1,vpn2}`
  plus `~/ParanoidX/configs`.

## Backend pitfalls fixed in ac2ab08

1. **`saveConfigFile` type `"auto"` returned `os.ErrInvalid`** — only vpn1/vpn2 were
   accepted, so subscription imports silently never saved. Fix: `"auto"` routes by proto
   — xray-family (vmess/vless/trojan/shadowsocks/hysteria2) → `vpn2/`, everything else
   (openvpn/wireguard) → `vpn1/`.
2. **`fetchSubscriptions` downloaded each URL as ONE config.** Real subscription bodies
   are base64-encoded URI lists (or plain URI-per-line). Correct flow: fetch → if content
   has no `://`, try base64 StdEncoding then URLEncoding decode → split lines → import
   each recognized URI (`vmess:// vless:// trojan:// ss:// ssr:// hysteria2:// hy2://`)
   as its own file `sub-<proto>-<unixnano>.conf`. Cap ~50 per subscription.
3. Proto sidecar: every config file needs a sibling `<file>.proto` containing the plain
   proto name; `listConfigFiles` reads it for the `proto` column.

## Invisible-config gotcha

An `.ovpn` sitting at `client-bridge/` root is NOT listed anywhere (only vpn1/vpn2/configs
dirs are scanned). Move it into `vpn1/` and add the `.proto` sidecar:

```bash
cp "United States_Atlanta_premium.ovpn" ~/.local/share/ParanoidX/client-bridge/vpn1/us-atlanta-premium.ovpn
echo openvpn > ~/.local/share/ParanoidX/client-bridge/vpn1/us-atlanta-premium.ovpn.proto
```

## Dashboard config page

- Renders two cards: «Конфигурации VPN» (file table + upload/import-url/scan/auto/reset/wipe)
  and «Подписки» (list with remove, add-by-URL input, watch_dir editor).
- Fetch button shows toast then `setTimeout(()=>D.load('config',true), 6000)`.
- JS handlers: `_saveAuto(subs,wd)`, `subAdd()`, `subRemove(i)`, `subSaveWatchDir()`,
  `cfgFetchSubs()` in `dashboard/assets/js/main.js`.

## Verified result

One real fetch run imported **222 configs**: 106 vless / 100 vmess / 132 trojan /
100 shadowsocks + hysteria2 + us-atlanta ovpn. Full 16-page harness re-run passed
(332 KB rendered HTML, zero stuck pages).

## Rebuild & redeploy node binary

```bash
cd /home/thomas/ParanoidX && go build -o ParanoidX.new ./cmd/ParanoidX
mv ParanoidX ParanoidX.old && mv ParanoidX.new ParanoidX && kill <old-pid>
```
Restart via `terminal(background=true)` (foreground shells reject nohup/& wrappers):
`./ParanoidX -listen 0.0.0.0:8000 -data ~/.local/share/ParanoidX`.
Verify `/api/health`, then rerun the full 16-page Node harness
(see `references/dashboard-js-rebuild-workflow.md`).