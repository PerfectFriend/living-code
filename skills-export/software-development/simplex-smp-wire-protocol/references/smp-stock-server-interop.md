# Stock smp-server interop (official image, Docker) — hello layouts, pinning, channel binding

Ground truth captured against `simplexchat/smp-server:latest` in Docker on 127.0.0.1:5223 (TLS 1.3). Use when wiring simplex-rs to the official server, not just public relays.

## Running the official server

```
docker run -d -p 127.0.0.1:5223:5223 -v <certdir>:/certificates -e ADDR=0.0.0.0:5223 simplexchat/smp-server:latest
```

- The image requires a **4096-bit RSA** cert pair named `0.0.0.0:5223.crt` / `0.0.0.0:5223.key` in `/certificates` (2048-bit is rejected: "unsupported HTTPS credentials, required 4096-bit RSA"). Generate with `openssl req -x509 -newkey rsa:4096 ...`.
- The container may serve its own generated cert instead of the mounted one — **always compute the pin from the SERVED chain**, never from the mounted file:
  `echo | openssl s_client -connect 127.0.0.1:5223 2>/dev/null | openssl x509 -outform DER | sha256sum | cut -d' ' -f1 | xxd -r -p | base64 | tr '+/' '-_' | tr -d '='`

## Wire layouts observed on stock v23

- **Block framing** (all SMP): `u16 BE contentLen | payload | '#' padding` to the block size. `pad()` already writes the length prefix — never add a manual one.
- **Server hello**: stock v23 serves `u16 min | u16 max | u8 sidLen(0x20) | sid(32B) | tag 0x02 | u16 len | cert DER`. Legacy/public-relay form: `u16 min | u16 max | shortString sid | Maybe authPubKey`. **Parse both** — try shortString first, fall back to u8-len; accept Maybe tags `'0'/'1'`, `0x00/0x01`, and `0x02` (stock v23 Just).
- **Client hello** — emit in STOCK field order with BINARY tags (public relays accept this too):
  `u16 v | Large keyHash(32B) | proxy Bool 0x00/0x01 | authPubKey Maybe (0x01 + Large SPKI DER / 0x00) | clientService Maybe 0x00 (v>=16)`.
  Parser must also accept the legacy ASCII order (`'T'/'F'` proxy AFTER auth) for our own older servers.
- **Open item**: the stock server currently answers our client hello with an all-padding block (`'#'` × payload) = handshake rejected. Byte-diff our hello against `scripts/smp_tls_probe.py` output before changing anything else — an all-padding response is the rejection signal, not a crypto failure.

## Pinning rules

- keyHash = base64url-nopad(SHA-256(cert DER)). For a single-cert self-signed chain the pin IS the leaf: accept when `sha256(end_entity) == pin` WITHOUT webpki chain verification (webpki cannot anchor a self-signed leaf lacking CA:TRUE — that false rejection cost a full debugging round).
- Chain-pin path (real CA chain): pin = last cert of the chain, and the leaf must still verify against that anchor (blocks `[evil_leaf, pinned_CA]` MITM).
- Wrong pin ⇒ `InvalidCertificate(UnknownIssuer)` from the pin verifier — that error means PIN MISMATCH, not a broken chain.

## Channel binding (sessionId)

- Stock binds sessionId to the **TLS 1.3 Finished verify_data** (32B SHA-256 / 48B SHA-384). rustls 0.23 CANNOT export Finished — only the exporter secret, which NEVER equals a stock peer's sid.
- Rules: empty sid on a TLS connection = refuse. sid == exporter binding = OK (our own rustls peers). Finished-shaped sid (32/48B) accepted ONLY with `SMP_ALLOW_FINISHED_SID=1` set (interop probes) — silently accepting any 32B sid lets a rewritten-sid MITM through; there is a regression test for exactly that.
- openssl backend (feature `v71-probes`) CAN recompute Finished — use it when strict Finished verification is required.

## Version negotiation

- Effective version = `min(client_max, server_max)` when `[server_min, server_max]` overlaps `[client_min, client_max]`, else fail-closed (None). Stored as `Client::negotiated_version` / `AsyncSmpClient::negotiated_version` from the server hello.
