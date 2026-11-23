# Official SimpleX agent link formats (smp-rs)

Reference implementation: simplexmq **7.0.1.0** (stable).
Authoritative code: `simplexmq/src/Simplex/Messaging/Agent/Protocol.hs`.

## Queue URI (one queue)

```
smp://<keyHashB64>@<host>[:<port>]/<senderQueueIdB64>#/?v=<range>&dh=<x509B64>[&q=c]
```

- `keyHash` — 32B router identity (SHA-256 of the CA SPKI), base64url.
- queue id in the path is the **sender** queue id: the id the peer uses when
  sending INTO that queue (NOT the subscriber id).
- `dh=` — the **recipient's** DH public key in X.509/SPKI DER, base64url
  (the sender derives the shared secret from it).
- `q=c` — contact mode (sub_mode `C`), `q=m` — messaging mode.
- Default port 5223 is omitted.
- Version range: `v=1` (single) or `v=1-2` (range).

## Connection link (invitation / contact)

```
simplex:/invitation#/?v=<agentVersionRange>&smp=<urlencoded queueUri>&e2e=<urlencoded e2e>&data=<urlencoded profile>
simplex:/contact#/?v=..&smp=..&data=..
```

- `smp=` value is percent-escaped (unreserved chars kept); multiple queues are
  joined with `;` BEFORE escaping.
- `v=` is the **agent** version range (not the SMP version range).
- `e2e=` holds the e2e ratchet params. The official client uses **X448 X3DH**
  params; smp-rs uses **PQDR** (X25519 + SNTRUP761) params, binary-encoded —
  so the link parses in the official client but the handshake does not complete.
- `data=` carries the client profile (free-form).

## Gotchas

1. base64url is **without padding** in the official form; the reference parser
   accepts padded input too.
2. A streaming base64url decoder must not pad the input with `'A'` and then emit
   a trailing byte — that silently appends a zero byte (bit-exactly wrong).
3. Escaping is applied to the *value* of `smp=`, so the result contains
   `%3A%2F%2F` and never a raw `smp://` inside the query.
4. Do not confuse `senderId` (the id used when sending) with the subscriber id.
5. The official agent message layer is `agentVersion + "C"/"M"/"I"/"R"` with
   X448 ratchet params; smp-rs implements the older `"I"/"D"/"M"` subset with
   JSON connInfo — link-compatible, envelope-incompatible.

Implemented in `src/agent_link.rs` (encode + parse + tests).
