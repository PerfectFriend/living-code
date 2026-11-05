# arti-client 0.47 onion-service API

Verified against the vendored sources in `$CARGO_HOME/registry/src/*/arti-client-0.47.0` (always read the local source before patching — see SKILL.md, "Offline cargo registry").

## Cargo setup

```toml
[features]
default = ["tor"]
tor = ["dep:arti-client", "dep:tor-rtcompat", "dep:tor-cell", "dep:safelog", "dep:tracing-subscriber"]

[dependencies]
arti-client        = { version = "0.47", optional = true, features = ["experimental-api", "keymgr"] }
tor-rtcompat       = { version = "0.47", optional = true }
tor-cell           = { version = "0.47", optional = true }
safelog            = { version = "0.10", optional = true }
tracing-subscriber = { version = "0.3", optional = true, features = ["env-filter"] }
```

`tor-cell` and `safelog` must be direct deps: their types cross crate boundaries in public signatures. Runtime opt-out of the feature at runtime is via an env var (e.g. `NEXXUS_TOR=0`), not by changing `default`.

## Bootstrap

```rust
let config = arti_client::config::TorClientConfigBuilder::from_directories(state_dir, cache_dir).build()?;
let client = arti_client::TorClient::create_bootstrapped(config).await?;
```

`TorClientConfig` has no `state_dir`/`cache_dir` setters in 0.47 — directories go through the builder. The client is generic over the runtime; alias `TorClient<PreferredRuntime>` behind the `#[cfg(feature = "tor")]` gate.

## Publish an onion v3 service

```rust
use tor_hsservice::config::OnionServiceConfigBuilder;
use tor_hsservice::HsNickname;

let svc_cfg = OnionServiceConfigBuilder::default()
    .nickname(HsNickname::from_str("nexxus")?)
    .build()?;
let svc = client.launch_onion_service(svc_cfg).await?;   // launch_, NOT create_

let onion = format!("{}.onion",
    safelog::DisplayRedacted::display_unredacted(svc.onion_service_id()).to_string());

// rendezvous servicing — spawn once, run forever:
tokio::spawn(async move {
    let mut stream_requests = svc.hs_circ_pool_handle_rend_requests_stream();
    while let Some(req) = stream_requests.next().await {
        let _ = svc.hs_circ_pool.handle_rend_requests(req).await;
    }
});

// incoming application connections:
while let Some(req) = incoming_requests.next().await {
    let stream = req.accept(tor_proto::client::stream::Connected::new_empty()).await?;
    // stream: DataStream, feed it to the P2P accept path
}
```

Key facts:

- `launch_onion_service` returns the running handle; `create_onion_service` only creates it — without the running handle plus `handle_rend_requests`, no rendezvous is serviced.
- `handle_rend_requests` must be driven in a spawned task; its absence is the classic "IPT success, then hang" failure.
- `StreamRequest::accept(Connected::new_empty())` yields the `DataStream` for the application.
- `HsId`'s `Display` is redacted on purpose; use `safelog::DisplayRedacted::display_unredacted` for the dialable address.

## Dial an onion

```rust
let stream: arti_client::DataStream = client.connect("<addr>.onion:<port>").await?;
```

`DataStream` implements tokio `AsyncRead + AsyncWrite + Unpin + Send`. Make frame IO generic over `S: AsyncRead + AsyncWrite + Unpin + Send` so TCP and onion connections share the same handshake/frame code.

## Layer-by-layer verification log map

Init tracing with an `EnvFilter`, default `warn,arti_client=info,tor_hsservice=debug,tor_hsclient=debug`:

| Stage | Log target / signature | Meaning |
|---|---|---|
| Bootstrap | `arti_client` — `Bootstrapped 100%` | client online |
| Descriptor upload | `tor_hsservice` — HSDir events (8/8) | onion address published |
| HS circuit / intro points | `tor_hsservice` — `IPT #n: success` | intro circuits established |
| Rendezvous | `tor_hsclient` (dial side) + service-side `handle_rend_requests` | `RENDEZVOUS2` sent/received |
| Application | `BEGIN` / `CONNECTED`, then frame bytes | stream open end-to-end |

A log that stops after `IPT success` means the service side is not servicing the rendezvous — check that `handle_rend_requests` is being driven, not that the dial is wrong.
