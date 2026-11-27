# TLS pinning + live interop against the official smp-server

Topical depth for `simplex-smp-wire-protocol` (SKILL.md is at the size limit —
keep new always-on rules short in SKILL.md and depth here).

## TLS keyHash pinning rules (stock SimpleX semantics)

- **A pin is sha256 of the served certificate DER (base64url, no padding) — and a self-signed relay cert pinned by its own hash MUST be accepted directly.** Do not require the pinned cert to act as a webpki CA anchor for the leaf: when `cert_fingerprint(end_entity) == key_hash`, accept immediately; only when the pin names a chain anchor (last intermediate) run the webpki leaf-verification path.
  *Why:* webpki's `anchor_from_trusted_cert` + `verify_for_usage` rejects a self-signed leaf used as its own anchor (no CA:TRUE), so a chain-only verifier fails closed on exactly the certs the pin was issued for. Stock simplex relays serve self-signed certs — this rule is what makes pinning work against them at all.
- **Compute the pin from the certificate the server actually SERVES, not from the cert file you mounted** — verify with `openssl s_client -connect host:port | openssl x509 -outform DER | sha256sum` before trusting a locally computed hash.

## Running official smp-server in Docker

```bash
docker pull simplexchat/smp-server:latest
docker run -d --name smp-official -p 127.0.0.1:5223:5223 \
  -v "$CERTDIR:/certificates" -e ADDR=0.0.0.0:5223 simplexchat/smp-server:latest
```

- The image requires `ADDR` (exits with "Please specify $ADDR" otherwise) and
  4096-bit RSA credentials at `/certificates/<host>:<port>.crt|.key` — a 2048-bit
  cert is rejected ("unsupported HTTPS credentials, required 4096-bit RSA").
- Generate a CA-capable cert if you want the server to serve YOUR cert:
  `openssl req -x509 -newkey rsa:4096 -nodes -days 2 -subj '/CN=localhost' -addext 'subjectAltName=IP:127.0.0.1,DNS:localhost' -addext 'basicConstraints=critical,CA:TRUE' ...`
- The server may still serve its own generated cert: ALWAYS take the pin from the wire:
  ```bash
  PIN=$(echo | openssl s_client -connect 127.0.0.1:5223 2>/dev/null \
        | openssl x509 -outform DER 2>/dev/null | sha256sum \
        | cut -d' ' -f1 | xxd -r -p | base64 | tr '+/' '-_' | tr -d '=')
  smp-client --tls localhost "$PIN" 127.0.0.1:5223
  ```

## Dumping the raw server hello before touching the parser

```python
import socket, ssl
ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
s = ctx.wrap_socket(socket.create_connection(('127.0.0.1', 5223), timeout=10))
data = b''
while len(data) < 1100:
    c = s.recv(1100 - len(data))
    if not c: break
    data += c
ln = int.from_bytes(data[0:2], 'big'); p = data[2:2+ln]
# stock v23: u16 min, u16 max, u16 sid_len, sid, maybe-tag(0/1), u16 spki_len, spki
```

- **Before changing a handshake parser, dump the raw peer bytes** with a 10-line python `ssl` probe — a "bad Maybe tag" parse error means the byte layout drifted, not that the peer is broken.
- **Beware unpad/rstrip of trailing zero bytes** — it can silently eat a zero byte at the end of the session id and shift every later field.

## SMP version negotiation

- **Negotiate as `min(client_max, server_max)` when `[server_min, server_max]` overlaps `[client_min, client_max]`, else fail closed with `None`.** Store the result on the client (`negotiated_version`) at handshake time; never assume the server's max equals yours.

## Ratchet snapshot versioning

- **Version the snapshot format with a leading version byte and keep legacy reads working** (legacy blobs start with a u32 length whose high byte is 0, so byte `2` is an unambiguous v2 marker). When adding fields (e.g. dual DH alg + DH public key), write ALL new fields in the new branch and read them conditionally.
  *Why:* snapshot/restore is a hand-rolled binary format with no schema check; a writer/reader field-count mismatch fails as AUTH errors or "short snapshot" at decrypt time, not as a compile error.

## Public-relay live harness

`scripts/live_interop.sh` exercises SMP v17..v23 + XFTP v4 + NTF v3 against public relays with CA pinning (PING/PONG, queue create/send/ack, chunked 1 MiB XFTP roundtrip). Proxy probes are expected to be refused server-side (`CMD SYNTAX`) on public relays — that is the correct outcome, not a failure.
