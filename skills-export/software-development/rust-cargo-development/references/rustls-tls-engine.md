# TLS 1.3 server engine recipe (rustls 0.23 + rcgen 0.14)

Use when building a Rust TCP/TLS protocol server that must expose a simplexmq-style
network surface: TLS 1.3, ALPN `smp/1`, self-signed Ed25519 2-cert chain, client pins
the router by keyHash = SHA-256(offline SPKI).

## Crate pins that resolve on crates.io

- `rustls = { version = "0.23", default-features = false, features = ["aws_lc_rs", "logging", "std"] }`
- `rcgen = "0.14"`
- **Never add `pki-types` as a direct dependency.** The crate was renamed to
  `rustls-pki-types`; `pki-types = "0.12"` fails with `no matching package named pki-types found`.
  Take cert/key types from the re-export: `rustls::pki_types::{CertificateDer, PrivateKeyDer, PrivatePkcs8KeyDer, ServerName, UnixTime}`.

## rcgen 0.14 API (differs from 0.13 — read vendored source before coding)

- `KeyPair::generate_for(&PKCS_ED25519)`.
- CA: `let ca = CertifiedIssuer::self_signed(offline_params, offline_kp)?;` — owns cert+key; `ca.der()`, `ca.key()`.
- Leaf: `let cert = online_params.signed_by(&online_kp, &ca)?;` — `signed_by` takes `&Issuer`; `CertifiedIssuer` derefs to `Issuer`, so `&ca` coerces.
- `key.public_key_raw()` returns `&[u8]` (NOT a `Result`) — `try_into()` to `[u8; 32]`.
- EKU enum is `ExtendedKeyUsagePurpose::ServerAuth` (not `ExtendedKeyUsageType`).
- `key.serialize_der()` → PKCS#8 DER → `PrivatePkcs8KeyDer` for rustls.
- keyHash = SHA-256 of the offline SPKI. Ed25519 SPKI is a fixed 44-byte template
  (`30 2a 30 05 06 03 2b 65 70 03 21 00 <32 raw>`). Build it from the raw pub key, or
  extract SPKI from a cert DER by scanning for that 12-byte prefix (what the pin verifier does).

## rustls 0.23 config

Server:
```rust
let provider = rustls::crypto::aws_lc_rs::default_provider();
let mut cfg = ServerConfig::builder_with_provider(Arc::new(provider))
    .with_protocol_versions(&[&rustls::version::TLS13])?
    .with_no_client_auth()
    .with_single_cert(chain, PrivateKeyDer::Pkcs8(key))?;
cfg.alpn_protocols = vec![b"smp/1".to_vec()];
```

Client pins by keyHash — implement `rustls::client::danger::ServerCertVerifier`:
- `verify_server_cert`: scan the presented chain for a cert whose SPKI SHA-256 == key_hash →
  `Ok(ServerCertVerified::assertion())`; else `UnknownIssuer`.
- `verify_tls13_signature`: delegate to
  `rustls::crypto::verify_tls13_signature(msg, cert, dss, &default_provider().signature_verification_algorithms)`
  — this verifies the TLS handshake CertificateVerify against the leaf key, which is what
  actually binds the session to the holder of the leaf private key.
- `verify_tls12_signature`: return `Err` (TLS 1.3 only).
- `supported_verify_schemes`: `ED25519` plus ECDSA/RSA fallbacks.

Client config: `ClientConfig::builder_with_provider(..).with_protocol_versions(&[&TLS13])?`
`.with_custom_certificate_verifier(Arc::new(PinVerifier{..})).with_no_client_auth()`; set `alpn_protocols`.

## Concurrency: the non-blocking single-writer pump

`rustls::StreamOwned` cannot be split into separate reader/writer (unlike `TcpStream::try_clone`),
so one thread per connection OWNS the stream and multiplexes:

- Set the underlying `TcpStream` non-blocking BEFORE wrapping in `StreamOwned`. The pump then
  reads with single `read()` calls that return `WouldBlock` when idle.
- Keep a persistent partial-read buffer; accumulate until the fixed block size (16384), then process.
- Cross-connection pushes (e.g. deliver a queued message to a subscriber) go through a
  per-connection `mpsc::Sender<Vec<u8>>` outbox; the pump drains it each loop and writes.
  Never write to another connection's socket from a handler thread — that races the owner.
- On a non-blocking socket, `std::io::Read::read_exact` / `Write::write_all` do NOT retry
  `WouldBlock`/`TimedOut`. Use tolerant helpers that loop and retry on those error kinds.
- Loop with a 1–2 ms sleep to avoid busy-spin; break on EOF or hard error.
- The client can stay blocking (request/response + a recv loop for pushed messages).

## Handshake after TLS

Server sends padded routerHello (`word16 minVer, word16 maxVer, shortString sessionId`),
client answers padded clientHello (`word16 version, shortString keyHash, bool proxy, byte service`).
Plain TCP: `sessionId = ""`. Over TLS, binding `sessionId` to tls-unique is the known follow-up
for interop with real simplexmq clients; with both ends ours, `""` is consistent and the
authenticator still signs over `sessionId`.

## Verify before claiming

`cargo build` → `cargo test` → a live run (server `--tls` + client over TLS) before reporting
the engine works. Read vendored dep sources under `$CARGO_HOME/registry/src/*/<crate>-<ver>/`
before coding against an unfamiliar API — one wrong signature costs a full dependency rebuild.
