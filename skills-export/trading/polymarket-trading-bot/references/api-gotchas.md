# Polymarket API Gotchas (verified 2026-08-25)

## Endpoints

### Gamma REST — `https://gamma-api.polymarket.com/markets`
- Public, **no API key**. List markets: `?limit=N&active=true&closed=false&order=volumeNum&ascending=false`.
- Returns `clobTokenIds` as a **JSON-encoded string**: `'["0xabc...","0xdef..."]'`.
  Normalize: `json.loads(m["clobTokenIds"])` → list of token ids.

### CLOB — `https://clob.polymarket.com/prices-history`
- Query param **`market=<clobTokenId>`** — a NUMERIC token id from
  Gamma's `clobTokenIds`. CORRECTED 2026-08-25 evening: earlier notes
  claiming "conditionId required" and "always empty" were WRONG — the
  emptiness was caused by passing the conditionId itself:
  - `market=<conditionId>` → **HTTP 200 with EMPTY `{"history":[]}`**
    (silent trap — no error, looks like "no data exists").
  - `market=<numeric tokenId>` → **works**: e.g. 721 points for a live
    market with `interval=1d&fidelity=2`, rows `{"t": unix_sec, "p": 0..1}`.
- Resolution path: conditionId → Gamma `?condition_ids=<id>` → first
  token (YES) → query CLOB.
- Missing time filter → HTTP 400 `"invalid filters: the time component
  is mandatory"`; use `interval=1d|max|1w|6m...`.
- Depth varies per market; verify per market, don't assume.

### Format of a price point
When history IS available (paid source), rows are `[unix_seconds, price]` or
`{"t": unix_seconds, "p": price}` with price in 0..1.

## Geoblock / TLS
- On many networks `gamma-api.polymarket.com` and `clob.polymarket.com` present
  a Spanish-government cert: `CN=*.juegoilegal.es` (DIR. GRAL. ORDENACIÓN DEL
  JUEGO, Madrid). `curl`/`requests` fail TLS (`subject name mismatch`).
- Bypass: **Tor SOCKS5** `socks5h://127.0.0.1:9050` (or 9150). Works through it.
- Or a **private v2ray subscription** as SOCKS5 exit (never a public dump repo).

## Python SOCKS
`requests` alone errors: `Missing dependencies for SOCKS support`. Fix:
`uv pip install 'requests[socks]'` (adds PySocks). Then:
```python
proxies = {"http":"socks5h://127.0.0.1:9050","https":"socks5h://127.0.0.1:9050"}
r = requests.get(url, proxies=proxies, timeout=40)
```
Use `socks5h://` (the `h` = resolve DNS through the proxy, required for
`.onion`/geoblocked hosts).

## Don't confuse proxy roles (ParanoidX box)
- Ports `10812`/`10813` on this host = **incoming** vless-REALITY tunnels
  (clients → node). NOT a SOCKS5 exit.
- Tor on `127.0.0.1:9050`/`9150` = the actual SOCKS5 exit to the internet.
- For experiments, run an **isolated** xray SOCKS5 on its own port (e.g. 10808)
  from the user's subscription; do NOT modify the live ParanoidX node.
