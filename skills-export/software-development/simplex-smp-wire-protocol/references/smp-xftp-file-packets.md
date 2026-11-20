# XFTP-style file packets over the SMP block transport

Implemented in `~/Projects/simplex-rs/src/xftp.rs` + server dispatch in `server.rs`. This is XFTP-*style* over the same 16384B block transport as SMP commands. For the REAL XFTP protocol (HTTP/2+TLS, ALPN `xftp/1`) see `references/xftp-http2-interop.md` — live interop with xftp-server v6.5.0.17 (handshake, PING→PONG, FNEW→SIDS) is implemented in `src/bin/xftp_h2.rs`.

## Wire format

Commands (inside a normal SMP transmission):
- `FNEW <u64 size BE> <short digest(32B)> <short senderKey SPKI DER>` — sender-signed → `FID <short packetId(16B)>`
- `FPUT <short packetId> <u32 offset BE> <Large chunk>` — sender-signed → `OK`
- `FGET <short packetId> <u32 offset BE>` → `FDATA <u32 offset BE> <Large chunk>` (one or more per response block)
- `FDEL <short packetId>` — sender-signed → `OK`

Responses: `FID`, `FDATA`, `OK`, `ERR <type>` (`NO_FILE`, `AUTH`, …).

## Crypto

- File key: random 32 bytes. Chunk encryption: **raw NaCl secretbox** (XSalsa20-Poly1305, key used directly, NO HSalsa20 beforenm) — `raw_secretbox_encrypt/decrypt` in crypto.rs. Wire chunk = `nonce24 || mac16 || ciphertext`.
- File is zero-padded to a multiple of the plaintext chunk size (15KB = 15360B; wire chunk = 15400B, fits one 16384B block with transmission overhead).
- `digest` = SHA-256 over the PADDED plaintext; verified on download (`DIGEST` mismatch → error).

## File description (out-of-band, key=value lines, hex values)

```
smp-xftp/1
id=<packetId hex>
size=<padded size>
digest=<sha256 hex>
key=<file key hex>
chunk=15360
chunks=<n>
```

## Block-fitting rule

One 15KB chunk ≈ one full block. Never pack two `Large`-carrying transmissions into one response block — paginate with the request offset (`FGET pid offset` returns as many chunks as fit one block, client loops `offset += got` until `chunks`). Same rule applies to any command with a `Large` field.

## Auth

FNEW/FPUT/FDEL must carry a valid Ed25519 transmission signature (`verify_sign`) against the sender key registered at FNEW; impostor keys get `ERR AUTH`.

## e2e test

`tests/xftp.rs::xftp_file_roundtrip`: 40KB payload → 3 chunks → upload, description encode/decode round-trip, download on a fresh connection → byte-exact prefix + zero padding + digest match, impostor FDEL rejected, FDEL by sender → subsequent FGET `ERR NO_FILE`.
