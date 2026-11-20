# Safe systemd unit generation from untrusted config

Use when app code renders a `.service` unit text from user-editable config instead of shipping a static file.

## Escaping rules (the unit renderer returns `Result`)

| input | output | why |
|---|---|---|
| any control char (incl. `\n`) | `Err` — reject, never interpolate | a newline starts a new directive → injection |
| `\` | `\\` | escape char inside quoted values |
| `"` | `\"` | would close the quoted value early |
| `%` | `%%` | systemd specifier expansion (`%h`, `%i`, `%%`) |
| `$` | `$$` | ExecStart is shell-expanded |

- Always quote paths: `ExecStart="/path/bin" "/path/store"`, `WorkingDirectory="/path"`.
- Env var names whitelist: `^[A-Z0-9_]+$` with the project prefix (`NEXXUS_...`) — anything else → `Err`.
- Values go inside `Environment="KEY=value"` with the same escaping applied.

## Hardening defaults for every generated unit

`NoNewPrivileges=yes`, `PrivateTmp=yes`, `TimeoutStopSec=30`, `StartLimitIntervalSec=300`, `StartLimitBurst=5`, `Restart=on-failure`, `RestartSec=5`.

## Tests — write RED first (failing test, then the fix)

1. **Injection**: a config value containing a newline followed by `ExecStartPre=/bin/sh ...` → renderer must return `Err` (or produce a unit with exactly one `ExecStart=` and no `ExecStartPre`).
2. **Specifiers/expansion**: value `/tmp/%h/$HOME.log` → output contains `%%h` and `$$HOME`; no live `%h`/`$HOME`.
3. **Env key**: a bare `PATH`, a lowercase name, or a name containing `;`/spaces → `Err`.
4. **Property test**: N=10 000 arbitrary strings (deterministic LCG; alphabet includes `\n \0 % " $ ; # =`): render → `Err`, OR the unit has exactly one `ExecStart=` line and every non-empty line's directive is in an `ALLOWED_UNIT_DIRECTIVES` allowlist. (proptest is fine when available offline; a seeded LCG loop needs no new dependency.)
5. Pass paths to the renderer explicitly in tests — never assert on a build-host path.

## Paths: one resolver module

All daemon paths (binary, store, log, api token, config dir) come from ONE module with env overrides: `NEXXUSD_BIN`, `NEXXUS_STORE`, `NEXXUS_DATA_DIR`, `NEXXUS_CONFIG_DIR`, `NEXXUS_LOG_FILE`, `NEXXUS_API_TOKEN_FILE`. Never hardcode `/home/<user>/...` anywhere — generated units must be machine-independent. Before adding a path, grep the crate for the literal it would duplicate (`grep -rn '\.nexxus\|/home/' src-tauri/*.rs`).

## Config validation (hand-rolled key=value config, not serde)

- Reject control chars in EVERY string field — they flow into unit files and JSON.
- Parse addresses as `std::net::SocketAddr`, not "contains ':'" (`127.0.0.1:abc` must fail).
- List fields: fixed shape (e.g. exactly 64 hex chars for ed25519 keys).
- Path fields: absolute only. Version fields: charset whitelist `[0-9A-Za-z._-]`. Numeric fields: explicit bounds (e.g. epoch_secs 1..=86400).
- Test: a config with `\n` in each string field must fail `validate()`/save.

## CSP (tauri.conf.json)

- `script-src`: NO `'unsafe-inline'`. Before removing it, verify zero inline scripts: regex `<script(?![^>]*src=)` over `src/index.html`; move any found into files.
- `style-src` / `style-src-attr 'unsafe-inline'` is acceptable ONLY because the UI uses `style=""` attributes — never extend inline to `script-src`.
- `connect-src` must include the daemon's endpoints (`ws://127.0.0.1:*`, `http://127.0.0.1:*`) or the dashboard cannot reach the local API.

## Verify before claiming done

`cargo test --bins` (all green) → `cargo clippy --bins -- -D warnings` (clean) → commit → push → `git ls-remote origin <branch> | cut -f1` == `git rev-parse HEAD`. A successful push message is not proof the ref moved — compare hashes.
