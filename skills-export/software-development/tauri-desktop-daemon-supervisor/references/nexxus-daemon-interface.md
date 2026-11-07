# NeXXus Rust Daemon — Control Surface Inventory

Complete map of the daemon's controllable surface, for building or extending a control panel. Grep the source to re-verify before relying on any name — this file is a starting map, not a substitute for the code.

## CLI commands (`nexxusd`)

| Command | Purpose |
|---|---|
| `serve [store-path]` | Run the daemon (this is what the supervisor spawns) |
| `init [--mnemonic <phrase>] [store-path]` | Create store + identity; prints the BIP39 mnemonic |
| `id [store-path]` | Print node identity (node_id, ed25519_pub, x25519_pub) |
| `status [store-path]` | One-shot status snapshot |
| `peers [store-path]` | List known peers |
| `peer add <IP:PORT>` | Add a peer to the peer table |
| `peer dial-onion <onion:PORT>` | Dial a peer over Tor |
| `upload <file>` | Split + store a file, prints the merkle root |
| `download <root-hex> <out-path>` | Fetch a file by merkle root |
| `test-por` | Proof-of-retrievability self-test |
| `test-interhost <IP:PORT>` | Cross-host retrieval test against a peer |
| `logs [-n <count>]` | Tail the daemon log |
| `benchmark` | Write/read/merkle throughput benchmark (JSON output) |

## JSON-RPC methods (local WebSocket API, `ws://127.0.0.1:4010`)

| Method | Response fields |
|---|---|
| `node_status` | `node_id`, `version`, `listen_addr`, `bound_addr`, `uptime_ms`, `peer_count`, `tor_enabled`, `paused`, `x25519_pub`, `ed25519_pub` |
| `node_peers` | array of `ConnectedPeerInfo { node_id, addr, direction, connected_at }` |
| `node_chunks` | `total_chunks`, `chunk_size_bytes`, `used_bytes`, `free_gb` |
| `node_epoch` | `epoch_number`, `merkle_root`, `total_bytes`, `signature_count`, `threshold`, `quorum_met` |
| `node_tor` | `enabled`, `onion_address`, `connected` |
| `node_smp` | array of `SmpMessageInfo { id, direction, sender_node_id, recipient_node_id, payload_size, status, timestamp }` |
| `node_id` | node identity string |
| `node_pause` / `node_resume` | pause/resume the node |
| `node_connect` | connect to a peer by address |
| `node_dial_onion` | dial a peer over Tor |
| `node_upload` | upload a file, returns merkle root |
| `node_download` | download by merkle root |
| `node_por` | proof-of-retrievability check |
| `node_test_interhost` | cross-host retrieval test |

The daemon's local API is the monitor's only supported control channel — prefer it over shelling out to the CLI for anything the API covers.

## Environment variables

| Variable | Default | Effect |
|---|---|---|
| `NEXXUS_LISTEN` | `127.0.0.1:4001` | P2P listen address |
| `NEXXUS_API_ADDR` | `127.0.0.1:4010` | Local API bind address |
| `NEXXUS_AUDITORS` | empty (deny-by-default) | Committee/auditor peer list |
| `NEXXUS_THRESHOLD` | — | Signatures needed for quorum |
| `NEXXUS_EPOCH_SECS` | `300` | Epoch duration in seconds |
| `NEXXUS_TOR` | enabled (`0` disables) | Tor transport toggle |
| `NEXXUS_LOG` | `~/.nexxus/nexxusd.log` | Log file path |
| `NEXXUS_SPECIFICATION_V` | — | Protocol specification version |

## On-disk paths

- Store (redb): `~/.nexxus/store.redb`
- Log: `~/.nexxus/nexxusd.log`
- Tor state: `~/.nexxus/tor`
- Node config the monitor owns: `~/.nexxus/node.conf`
- Onboarding progress: `~/.nexxus/onboarding.json`
- Backups: `~/.nexxus/backups/<timestamp>-<label>/` with a `manifest.json` holding sha256 of each file

## Identity

- BIP39 12-word mnemonic, generated on `init`; stored in the redb store, not in the config file.
- Ed25519 key via SLIP-0010 path `m/44'/999'/0'/0/0`.
- X25519 key derived from the seed with a domain-separated SHA-256.
- `node_id = SHA-256(ed25519 public key)`.
- Re-importing a mnemonic over an existing store replaces the identity and every address derived from it — treat as an explicit, confirmed action.

## Economy invariants

- Subscription cost `1.30` > storer income `1.25` NEXX/GB/day — this is the anti-loop invariant; a configuration that inverts it must be rejected.
- Vesting horizon: 56 days.

## Telegram notifications

- Token: `NEXXUS_TG_BOT_TOKEN`, else fallback to a `0600` secrets file under `~/.hermes/secrets/` — never inline a token into a unit file, config, log or report.
- Chat: `NEXXUS_TG_CHAT_ID`, with a built-in default for this deployment.
- The token value must never be returned by a Tauri command; report only `token_present` and `token_source`.
