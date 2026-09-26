# XRay Config Updater — Daily Cron (03:00)

Auto-fetches V2Ray subscription links from GitHub/local sources, imports them to the outbound pool, tests TCP connectivity, selects top-3 servers by latency, and updates both native and Docker XRay configs, then restarts XRay.

## Trigger
Cron: `0 3 * * * /home/thomas/ParanoidX/scripts/xray-config-updater.py >> ~/.local/share/ParanoidX/logs/xray-updater.log 2>&1`

## Key Files
- `/home/thomas/ParanoidX/scripts/xray-config-updater.py` — main updater script
- `/home/thomas/ParanoidX/scripts/v2ray-sources.txt` — sources list (GitHub URLs + local file)
- `/home/thomas/ParanoidX/scripts/v2ray-local.txt` — user's V2Ray links (one per line: `vless://...`, `vmess://...`, `trojan://...`, `ss://...`)
- `/home/thomas/.local/share/ParanoidX/logs/xray-updater.log` — rotateable log
- `/home/thomas/.local/share/ParanoidX/paranoidx/v2ray/outbounds.json` — pool of imported outbounds

## How It Works (condensed)
1. **Fetch**: Read sources from `v2ray-sources.txt`. For each URL: fetch, decode base64 if needed, extract `vless://...`, `vmess://...`, `trojan://...`, `ss://://` links
2. **Import**: Run `import-v2ray-links.py` to add links to the outbound pool (`outbounds.json`)
3. **Test**: Basic TCP connectivity test (`socket.connect_ex((host, port), timeout=5)`). Sort by latency, pick top-3
4. **Update**: Build XRay config with top-3 outbounds + freedom/blackhole fallbacks. Write to `~/bin/v2ray/config.json` and `docker/v2ray/config.json`
5. **Restart**: `pkill -f "xray run -c...`, then `docker compose -f docker-compose.yml -f docker-compose.override.yml restart xray`

## Pitfalls & Fixes
- **Compiled binary 404 issue**: `go build` sometimes doesn't register all init handlers. Fix: `go clean -cache` then rebuild, or use `go run ./cmd/ParanoidX/...` during development
- **Empty v2ray-local.txt**: If file exists but has no valid links, script exits gracefully — add real links (one per line, supported formats)
- **GitHub 404s**: Many public aggregator repos 404. Keep local `v2ray-local.txt` as primary source
- **XRay not restarting**: Ensure docker compose override has `xray` service defined (see `docker/docker-compose.override.yml`)
- **SOCKS5 test failure**: The test uses `socks` Python module — ensure `pip3 install PySocks` is available

## Verification
```bash
# Check last run
tail -20 ~/.local/share/ParanoidX/logs/xray-updater.log

# Check current config
cat /home/thomas/ParanoidX/docker/v2ray/config.json | python3 -c "import json,sys; d=json.load(sys.stdin); print('Outbounds:', len(d.get('outbounds',[]))); print('Top:', d.get('outbounds',[])[:3])"

# Check paranoidx status
curl http://127.0.0.1:8080/api/paranoidx/status
```
