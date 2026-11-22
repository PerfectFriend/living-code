# Real XFTP interop over HTTP/2 + TLS (verified live against xftp-server v6.5.0.17)

Client: `~/Projects/simplex-rs/src/bin/xftp_h2.rs` (tokio + tokio-rustls + h2 0.4, permissive cert verify — probe only). Command: `xftp-h2 <host> <port> <path-to-ca.crt>`.

## Transport

- TLS 1.3 only, ALPN `xftp/1` (single protocol, no fallback). Public relays (v7.1.x) speak XFTP protocol versions **1..4** (`currentXFTPVersion = VersionXFTP 4`), NOT v7 — a v7 clientHello is out of range.
- **Public relay v7.1.x — IMPLEMENTED AND LIVE-VERIFIED** (client `~/Projects/simplex-rs/src/bin/xftp_h2_v71.rs`, bin `xftp-h2-v71 <host> <port>`; verified PING→PONG, FNEW→SIDS, FPUT 64KB→OK against `xftp1.simplex.im:443`). Root-caused from simplexmq v7.1.0-beta.4 source (`XFTP/Server.hs`): the relay is **server-speaks-first** — POST an EMPTY body and get the padded `XFTPServerHandshake` (`versionRange | sessionId | authPubKey CertChainPubKey | webIdentityProof | [serverInfo Large]`); then POST the padded `XFTPClientHandshake` and get an EMPTY body = finalized. Posting a clientHello FIRST is what produced the old `ERR SESSION` wall: with SNI in use (`sniUsed && not webHello`) any non-empty first body without the `xftp-web-hello` header is rejected with `SESSION` before parsing. **Send NO SNI** (openssl: `Ssl::new(connector.context())` + `set_alpn_protos`, no `set_hostname`/`into_ssl(host)`; rustls always sends SNI) — without SNI you get the XFTP cert chain and a real serverHello. clientHello payload = `u16 version (min(4, serverMax); v7.1 relays advertise 1..4) | short keyHash | [v≥4: entitlementProof '0'] | Tail`; **keyHash is mandatory** — `keyHash /= SHA-256(CA cert DER, last cert of peer chain) → ERR HANDSHAKE`. entitlementProof `'0'` (Nothing) IS accepted for v≥4 (`verifiedEntitlement` returning Nothing only means no extended storage entitlement); a ZK badge is NOT required for basic commands. sessionId = **client TLS Finished verify_data, NON-empty on TLS 1.3 (48B observed via openssl `SSL_get_finished`)** — assert `serverHello.sessionId == own finished` and put it in every transmission as `short(sessionId)`. rustls 0.23 cannot provide the Finished message — use `openssl` + `tokio-openssl` (`ssl.ssl().finished(&mut buf) -> usize`). ALPN wire bytes for openssl: `set_alpn_protos(b"\x06xftp/1")`; min TLS1.3: `set_min_proto_version(Some(SslVersion::TLS1_3))`.
- HTTP/2 POST to `/` per protocol step. Request body = one block (or empty); response body = one block (or empty) — except FPUT (block + packet in the request) and FGET (block + encrypted packet in the response).

## Block framing (same as SMP)

`block = u16 BE unpadded-length | payload | '#' (0x23) padding to 16384`. The server unpads via the u16 length — padding bytes are ignored. Always slice dumps to `2 + u16len` before reading.

## Handshake (driven by client POSTs)

1. POST empty body → response = padded serverHello:
   `versionRange (u16 min, u16 max) | sessionId shortString (32B) | authPubKey (CertChainPubKey: u8 count, then per cert u16 len + DER, then u16 len + signed key DER) | webIdentityProof | Tail`
   - v6.5.0.17: this is the routerHello; sessionId is the tls-unique export (empty with old hs-tls on TLS 1.3). v7.1.x relays: same first step, but sessionId is the non-empty TLS Finished hash — assert it matches your own export.
2. POST padded clientHello: payload = `xftpVersion u16 (choose max, ≤3 for v6.5, ≤4 for v7.1 relays) | keyHash shortString (raw 32B = SHA-256 of the CA cert DER — MANDATORY on v7.1, mismatch → ERR HANDSHAKE) | [v≥4: entitlementProof, '0' = Nothing accepted] | Tail` → response is EMPTY (0 bytes) = handshake finalized. A non-empty response is `u16 len | error text` (e.g. `HANDSHAKE`, `SESSION`).

## Command blocks (batch-wrapped, unlike hello)

`payload = 0x01 (transmission count) | u16 tLen | auth | transmission`, then padded as a block.

- `auth` = shortString: `0x00` = none (PING), else `0x40` + 64-byte Ed25519 signature.
- `transmission = short(sessionId 32B) | short(corrId 24B) | short(entityId) | command` — **sessionId IS on the wire for XFTP** (unlike SMP v≥7).
- Signature is over the full transmission bytes `sessionId | corrId | entityId | command` (tForAuth), Ed25519 with the sender key.
- Response blocks: same framing; payload = `0x01 | u16 tLen | auth(0x00) | transmission`, response transmission echoes sessionId + corrId + entityId + response tag.

## Commands verified live

- `PING` (unsigned, empty entity) → `PONG`.
- `FNEW <short sndKey SPKI-DER Ed25519 (44B)> <u32 size BE> <short digest 32B> <u8 rcvCount> <per rcv: short SPKI-DER> <'0' basicAuth=None>` with empty entityId, signed → `SIDS <short senderId 16B> <u8 count> <short recipientId 16B>…`. Size must be a whole allowed packet (64KB/256KB/1MB/4MB) — otherwise `ERR SIZE` even with a valid signature. The digest is SHA-256 of the exact packet bytes uploaded later via FPUT.
- `FPUT` (entityId = senderId from SIDS, signed with the sender Ed25519 key, no command params): the **request body is the 16384-byte command block followed immediately by the raw packet bytes** (one POST body, `send_data` once with end_stream). → `OK`; the server stores the packet on disk (visible under the `-p` files dir). Verified live.
- `FGET <short rDhKey SPKI-DER X25519 (44B)>` (entityId = recipientId from SIDS, signed with the recipient Ed25519 key): the **response body is the 16384-byte FILE block followed by the encrypted packet** (`size + 16` bytes). FILE payload = `FILE <short sDhKey SPKI-DER X25519> <24-byte RAW nonce>`. Verified live: response = 16384 + 65552 bytes for a 64KB packet.
- **FILE packet decryption — VERIFIED byte-exact live** (also cross-checked in PyNaCl): the server uses the lazy stream cipher `LC.cbInit dhSecret cbNonce` from `Simplex.Messaging.Crypto.Lazy` = XSalsa20-Poly1305 streamed over the packet with a **TAIL tag**. Key = `HSalsa20(dh'(rDhPriv, sDhPub), 0^16)` — the NaCl `crypto_box` beforenm of the DH secret (NOT the raw DH secret). Nonce = the 24 raw bytes from the FILE response. Wire layout = `ciphertext || tag(16)` — reorder to NaCl `tag || ciphertext` before calling the `xsalsa20poly1305` crate (which natively expects `mac||ct`). Decrypt of a 64KB packet returned byte-identical plaintext to the uploaded file.
- `FNEW` at **v≥4** (`fileStorageTimeXFTPVersion = 4`) has an extra trailing field: `FNEW <short sndKey SPKI 44B> <u32 size BE> <short digest 32B> <u8 rcvCount> <short rcv SPKI>… <'0' basicAuth> <'0' storageHours Maybe Word32>` → `SIDS <short senderId> <u8 count> <short rcvId>… <'0' grantedStorageTime Maybe>`. FNEW at v<4 omits it.
- Not yet verified against the real server: FDEL, FACK.

## Crypto-verification procedure (when a decrypt fails)

Framing bugs and crypto bugs look identical from inside the client. Dump the full vector to JSON (private key, peer pub, nonce, ciphertext — hex), then brute-force the variant matrix in Python/PyNaCl before touching Rust again:

- key ∈ { raw `crypto_scalarmult(priv, peer_pub)`, beforenm `crypto_box_beforenm(peer_pub, priv)` }
- nonce ∈ { as-is, reversed }
- tag ∈ { head (`mac||ct`, NaCl order), tail (`ct||mac`, reorder for `crypto_secretbox_open`) }

The winning combination above (beforenm key, nonce as-is, tail tag) was found exactly this way — every single-variant guess failed, the matrix hit on the first pass. Never trust one hand-picked variant; the server may stream with a tail tag while the AEAD crate expects a head tag.

## h2 client gotchas (h2 0.4 / tokio)

- Request URI must be absolute (`https://host/`) so h2 sends `:scheme`/`:authority`; a relative `/` is rejected by the server as an illegal header.
- Send the request body via `send_request(req.map(|_| ()), false)` + `stream.send_data(body, true)`; read the RESPONSE from `resp.into_body().data()` — the request stream has no `recv_data`.
- **Flow control**: for response bodies larger than the initial 65535-byte stream window (any FGET of a 64KB packet), call `rbody.flow_control().release_capacity(chunk.len())` after EVERY consumed chunk — otherwise the server stalls mid-body and the read hangs (symptom: body read stops at ~65526 bytes and never ends).
- **The same window applies to the REQUEST body**: a request body larger than 65535 bytes (a 1MiB FPUT) must be sent in slices, waiting for the granted capacity between DATA frames (`poll_capacity`) — a single `send_data(whole_body, true)` never completes. Extract the file cycle into one function so the 64KiB and the 1MiB transfer share the path, and verify the download by sha256 rather than by length. Live-verified against xftp1.simplex.im: FPUT 1MiB → OK, FGET → 1048576 bytes decrypted, sha256 match.
- `tokio::time::timeout` needs the tokio `time` feature — add `"time"` to Cargo.toml or the build fails with "could not find `time` in `tokio`".
- Wrap response waits in `tokio::time::timeout` and add `eprintln!` checkpoints around send/await/read — a hung POST otherwise just looks like a silent timeout.

## Running the real xftp-server v6.5.0.17 locally (no root needed)

Binary from simplex-chat/simplexmq GitHub releases. The server hardcodes `/etc/opt/simplex-xftp` + `/var/opt/simplex-xftp`, so run it inside a user namespace with bind mounts over scratch dirs:

```
R=<scratch>/xftproot; mkdir -p $R/opt $R/var_opt $R/var_log $R/files
unshare -rm bash -c "mount --bind $R/opt /etc/opt; mount --bind $R/var_opt /var/opt; mount --bind $R/var_log /var/log; \
  xftp-server init -a ED25519 -n xftp.local --ip 127.0.0.1 -p $R/files -q 10gb; \
  sed -i 's/^port = 443/port = 8443/' /etc/opt/simplex-xftp/file-server.ini; \
  xftp-server cert; \
  exec xftp-server start"   # run via terminal(background=true)
```

- `-a ED25519` is mandatory: the default ED448 CA makes rustls fail the TLS handshake (HandshakeFailure) before ALPN.
- Port must be ≥1024 — binding 443 inside a user namespace fails (no CAP_NET_BIND_SERVICE over the shared network namespace).
- CA fingerprint (base64url) is in `fingerprint` next to the INI; the clientHello keyHash = raw SHA-256 of `ca.crt` DER.
- `init` requires `-p` (file storage path) and `-q` (quota); without them it prints usage and creates nothing.

## Debugging tips

- `ERR BLOCK` = the block failed framing/parse; `ERR SIZE` / `ERR AUTH` / `ERR CMD …` = command-level (signature, size, syntax were reached). Distinguish by whether the response echoes your corrId.
- Server errors arrive as a normal padded block whose payload ends with `ERR <TYPE>`; slice to `2 + u16len` before printing.

## Chunked files larger than one packet (live-verified against xftp1.simplex.im v7.1.x)

One XFTP "data packet" is a FIXED size — 64KB/256KB/1MB/4MB (`ERR SIZE` otherwise). A file larger than one packet is NOT one FNEW: it is split into whole packets, and **each chunk is its own FNEW/FPUT upload** (own sender/recipient Ed25519 keys per chunk, own `size` = chunk bodyPart size, own `digest` = SHA-256 of that chunk's encrypted body), downloadable per chunk via FGET on that chunk's recipientId. The out-of-band file description then lists per-chunk server/key/digest plus the WHOLE-FILE digest (SHA-512) for final verification.

Verified assembly rules (NeXX `rustcore/src/bin/xftp_chunk.rs`, `XFTP CHUNKED INTEROP OK` — 256KB file = 4 × 64KB packets vs xftp1.simplex.im:443, upload all → FGET all → reassemble → whole-file SHA-512 match → FDEL all):

- Chunk plaintext = `packetSize - 16` (secretbox tag); the LAST chunk is zero-padded to the full chunk plaintext size so every packet is exactly one allowed size.
- Inner layer: ONE file key for the whole file, raw secretbox per chunk; make the per-chunk nonce DERIVABLE instead of storing it in the description — e.g. `chunkNonce = fileNonce` with the last 8 bytes overwritten by the big-endian chunk index.
- Outer layer per chunk is unchanged: FGET returns `FILE sDhKey cbNonce` + packet; decrypt with `HSalsa20(DH(rDhPriv, sDhPub), 0^16)`, tail-tag wire layout (`ct||tag` → reorder to `tag||ct` for the crate).
- Digest in each chunk's FNEW = SHA-256 of that chunk's ENCRYPTED body (the exact FPUT bytes), not of plaintext and not of the whole file; whole-file SHA-512 goes into the file description only.
- FDEL each chunk with its own senderId/sender key after download (or on cancel) — chunks are independent packets server-side.
