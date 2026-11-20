# Local WS API auth contract (nexxusd, default 127.0.0.1:4010 — the actual port comes from node.conf `api` / `NEXXUS_API_ADDR`)

## Handshake sequence (per connection)

1. Client connects (WS upgrade).
2. Client sends `{"jsonrpc":"2.0","id":1,"method":"auth","params":{"token":"<64 hex>"}}`.
3. Server replies `result: {"authenticated": true}` and keeps the connection open —
   or `error: {"code": -32001}` and closes.
4. Client sends the real request `{"jsonrpc":"2.0","id":2,"method":...,"params":...}` on the SAME connection.
5. Server replies with the result and closes the connection.

Rules:
- Without a successful `auth`, only `ping` is answered (`{"result":{"pong":true}}`); any other method gets `error.code = -32001` (`ERR_UNAUTHORIZED`) and the connection is closed.
- One real request per connection after auth — clients must NOT open a second connection for the method.
- Fail-closed: if the daemon has no token configured, everything except `ping` is rejected.
- `ping` is intentionally unauthenticated so health checks (TCP/WS reachability) keep working without the token.

## Token storage

- Path: `$NEXXUS_API_TOKEN_FILE` or `~/.nexxus/api.token`.
- Format: 64 lowercase hex chars (32 random bytes). Created by nexxusd on first start with mode **0600**; if the file exists but is malformed, nexxusd refuses to start the API (fail-closed) rather than overwriting.
- Read-only for clients: node CLI (`cli.rs::ws_call`) and desktop monitor (`api_client.rs::read_api_token`) read the same file and perform the handshake above.

## Implementation map

- `crates/nexxus-node/src/api_auth.rs` — token generate/load/create, path resolution, perms.
- `crates/nexxus-node/src/local_api.rs` — `auth_gate()` pure function (unit-tested), `handle_ws` loop, `LocalApi::set_api_token`, `ERR_UNAUTHORIZED`.
- `crates/nexxus-node/src/main.rs` — loads/creates token at startup, exits 1 if impossible.
- Clients: `crates/nexxus-node/src/cli.rs` (`ws_call`), `nexxus-desktop/src-tauri/api_client.rs` (`api_call` does auth then method), `nexxus-desktop/src-tauri/guardian.rs` (delegates to `api_client`), `nexxus-desktop/test_api_client.rs`.
- The desktop monitor resolves the address from `node.conf` at runtime (`guardian::api_addr()` / `api_url()`) — never hardcode the port there; a hardcoded 4010 with `api=127.0.0.1:5010` in node.conf makes `wait_for_api_ready` time out and the UI shows «ошибка запуска nexxusd» while the daemon is fine. `tauri.conf.json` CSP: `connect-src 'self' ws://127.0.0.1:*`.

## Testing

- Unit: `auth_gate` — deny-without-auth, ping allowed, wrong token → error+close, right token → open+authenticated, fail-closed with `None`.
- Unit: token file — 0600 perms, idempotent load-or-create, corrupt file → error (no silent overwrite).
- Live smoke: `python3 scripts/ws_auth_smoke.py` against a running daemon (env `NEXXUS_API_ADDR`, `NEXXUS_API_TOKEN_FILE`; defaults `127.0.0.1:4010` / `~/.nexxus/api.token`) — 4 scenarios: `node_status` without auth → -32001 + close, `ping` → pong (connection stays open), wrong token → -32001 + close, correct auth → `authenticated`, then the real request on the SAME connection → result.
- Launch the smoke daemon isolated: scratch store + `NEXXUS_TOR=0 NEXXUS_LISTEN=127.0.0.1:4101 NEXXUS_API_ADDR=127.0.0.1:4010 NEXXUS_API_TOKEN_FILE=$SCRATCH/api.token nexxusd serve $SCRATCH/store.redb` (record PID, kill after). Never smoke against the real `~/.nexxus/store.redb` / real token.
