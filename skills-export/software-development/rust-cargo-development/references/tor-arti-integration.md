# Tor / arti-client integration (feature-gated Rust workspace)

Depth for the `tor` feature of the NeXX workspace. The workspace pins **arti-client 0.48**; the 0.47-era API
notes live in `references/arti-0.47-api.md` — diff the vendored source before relying on either.

## API facts that bite

- **`tor_rtcompat::PreferredRuntime` is an enum, not `TokioRuntime`.** Declaring `type TorClientType = tor_rtcompat::TokioRuntime` under `#[cfg(feature = "tor")]` fails — `PreferredRuntime` is the abstracted type this workspace uses.
  *Why:* arti-client 0.48 (same abstraction since 0.47) exposes `PreferredRuntime` as its runtime abstraction; concrete `TokioRuntime` is a different type and does not unify.
- **`TorClient` is generic over its runtime.** `Arc<TorClient<PreferredRuntime>>` mismatches the return of `create_bootstrapped` when the concrete type is inferred differently; alias the whole `TorClient<...>` behind the `#[cfg(feature = "tor")]` gate.
  *Why:* `create_bootstrapped` returns `TorClient<PreferredRuntime>`; `Arc` over a differently-parametrized `TorClient` is a distinct type.
- **`connect_onion` returns `arti_client::DataStream`, not `tor_proto::client::stream::DataStream`.** Do not import the tor_proto stream type for the onion-connect return.
  *Why:* the crate re-exports its own stream type; mixing crates' stream types fails type equality.
- **Gate every Tor-only item under `#[cfg(feature = "tor")]`, including `use std::sync::Arc`, type aliases, and `impl` blocks.** The non-Tor build must compile without them.
  *Why:* clippy's dead-code and unused-import analysis runs on all targets; ungated Tor-only imports fire `unused_imports` and `dead_code` under `-D warnings`.
- **arti-client 0.48 needs `features = ["experimental-api", "keymgr"]`**, and `tor-cell` + `safelog` must be enabled as direct optional deps (`dep:tor-cell`, `dep:tor-safelog`). When bumping arti, bump ALL `tor-*`/`arti-*` version lines in the same commit — mixed versions fail dependency resolution (`derive-deftly` conflicts).
  *Why:* the onion-service API and key management live behind those cargo features, and `tor_hsservice::KeyManager` types appear in public signatures across crate boundaries; undeclared transitive crates fail the build with unresolved-crate errors.
- **`TorClientConfig` in arti 0.48 has no `set_sokal_config`/`set_data_dir` setters — build it with `TorClientConfigBuilder::from_directories(data_dir, cache_dir).build()?`** and pass to `TorClient::create_bootstrapped(config)`. (Written against 0.47 — re-verify against vendored source after any arti bump.)
  *Why:* directory configuration moved into the builder; the old setter pair no longer exists.

## Onion service v3

- **Publish an onion v3 with `client.publish_onion_service(cfg).await?`** — `publish_` returns the running handle; drive rendezvous servicing in a spawned task via the service's `hs_circ_pool.handle_rend_requests(...)`, and answer incoming `StreamRequest`s with `req.accept(StreamOptions::default())`. The service config builder is `TorHServiceConfigBuilder::default().key_material(...).build()?`.
  *Why:* without `handle_rend_requests` the HS circuit is built (logs show `IPT ... success`) but no rendezvous is ever serviced, so remote dials connect the rend circuit and then hang forever on the application stream.
- **Render the v3 address unredacted: `safelog::DisplayRedacted::display_unredacted(&hs_id).to_string()` + ".onion".** `HsId`'s own `Display` is deliberately redacted.
  *Why:* printing `HsId` directly yields a masked placeholder, not the dialable address.

## Dialing an onion

- **Dial with `client.connect("<addr>.onion:<port>").await?` returning `arti_client::DataStream`**, which implements tokio `AsyncRead + AsyncWrite + Unpin + Send` — unify frame IO over a generic `S: AsyncRead + AsyncWrite + Unpin + Send` so the same P2P handshake code runs over TCP and onion streams.
  *Why:* per-stream-type copies of the frame code drift; one generic bound covers both transports.

## Bringing up a service through Tor

- **Verify onion bring-up layer by layer with `RUST_LOG=warn,arti_client=info,tor_hsservice=debug,tor_hsclient=debug`** (init via `tracing_subscriber::fmt` with `EnvFilter`): bootstrap → descriptor upload (HSDir) → HS circuit/IPT → rendezvous → BEGIN/CONNECTED.
  *Why:* each layer logs under its own target, so the last log line localizes which stage is stuck; "IPT success then silence" always means the HS side is not servicing the rendezvous.

## Dependency placement

- **Optional dependencies and `dep:` feature refs live only in the consuming crate's `Cargo.toml`, never the workspace root.** Workspace `[dependencies]` cannot mark a crate `optional = true`. Declare `dep:arti-client` and `dep:tor-rtcompat` in the crate's own `[features]`, then reference `{ workspace = true }` in `[dependencies]`.
  *Why:* cargo forbids optional workspace dependencies; they must be crate-local.
- **Probe/diagnostic binaries that need an optional native dep must declare `required-features` on their `[[bin]]` entry.** Without it the bin compiles in the default build and drags the sys-crate (e.g. `openssl-sys`) into every downstream build, including Android NDK. Verify BOTH configs after the change: `cargo check --no-default-features` (lib only, no sys-crate) and `cargo check --features <probe-feature>` (probes build) — cargo silently skips bins whose `required-features` are unmet, so a default-only check can look green while the probes are actually excluded.
  *Why:* `required-features` exclusion is invisible in a default build; only the two-config check proves the split works.
