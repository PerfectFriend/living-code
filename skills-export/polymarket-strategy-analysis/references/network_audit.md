# Network Audit: SOCKS5 exit IP and Gamma-connectivity check

## Goal
Verify that the SOCKS5 proxy (port 10815) exits via the expected country (Netherlands) and that Gamma API is reachable through it.

## Prerequisites
- ParanoidX node running with VPN1→VPN2→Tor chain
- SOCKS5 on 127.0.0.1:10815
- `curl`, `python3` with `requests` and `websocket-client`

## Commands

### 1. Check external IP via SOCKS5
```bash
curl -sS --max-time 20 -x socks5h://127.0.0.1:10815 "https://api.ipify.org" -o /tmp/ip.txt
cat /tmp/ip.txt
```
- Expected: IP in the 144.31.237.x range (Netherlands, Eygelshoven).
- If IP is your real ISP IP (e.g., 79.116.168.9), the proxy is not routing through the chain.

### 2. Check Gamma API connectivity via SOCKS5
```bash
curl -sS --max-time 25 -x socks5h://127.0.0.1:10815 "https://gamma-api.polymarket.com/markets?limit=1&active=true" -o /tmp/gamma.txt -w "HTTP %{http_code}\n"
head -c 100 /tmp/gamma.txt
```
- Expected: `HTTP 200` with real market data (not an error page or Cloudflare challenge).
- If you get `HTTP 000` or a challenge page (e.g. `juegoilegal.es` cert), the DPI is intercepting the connection.

### 3. Test WebSocket connectivity (expect BLOCK)
```bash
uv run python -c "
import websocket
ws = websocket.WebSocket()
try:
    ws.connect('wss://gamma-api.polymarket.com/markets', socket_timeout=20)
    print('WS CONNECTED')
    ws.close()
except Exception as e:
    print('WS BLOCKED or ERR:', str(e)[:120])
"
```
- Expected: Connection fails or returns HTML error page (`BIGipServer...juegoilegal.es`). This is DPI, not a bug.

### 4. Test CLOB book endpoint
```bash
curl -sS --max-time 30 -x socks5h://127.0.0.1:10815 "https://clob.polymarket.com/book?token_id=32338220190071351435772801779725302244575775216413325951443" -o /tmp/book.txt -w "len %{size_download}\n"
head -c 200 /tmp/book.txt
```
- Expected: Real orderbook data (bids/asks, 47 bids / 147 asks for political markets).

### 5. Full audit script (one-liner)
```bash
IP=$(curl -sS --max-time 15 -x socks5h://127.0.0.1:10815 "https://api.ipify.org")
echo "Exit IP: $IP"
if [[ "$IP" == 144.31.* ]]; then
  echo "NL exit: YES"
else
  echo "NL exit: NO ($IP)"
fi
curl -sS --max-time 20 -x socks5h://127.0.0.1:10815 "https://gamma-api.polymarket.com/markets?limit=1&active=true" > /dev/null && echo "Gamma REST: OK" || echo "Gamma REST: FAIL"
python3 -c "import websocket; ws=websocket.WebSocket(); ws.connect('wss://gamma-api.polymarket.com/markets', socket_timeout=10); print('WS: connected')" 2>&1 | head -1
```

## What the results mean
- **NL exit + Gamma REST OK + WS blocked**: You have the chain working for REST, but WebSocket is DPI'd. Use polling (`fetch_market_book`) not WS.
- **NL exit + Gamma REST FAIL + WS blocked**: Proxy chain is broken or ParanoidX is not routing.
- **NL exit NO + anything**: Wrong proxy; not the ParanoidX chain.

**Session 2026-08-24**: Exit IP `144.31.237.76` confirmed NL. Gamma REST `HTTP 200`. WS DPI-blocked. `prices-history` empty (API limitation).