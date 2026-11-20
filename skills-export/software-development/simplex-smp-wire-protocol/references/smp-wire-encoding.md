# SMP wire encoding reference (from simplex-chat/simplexmq Encoding.hs / Protocol.hs)

## Primitives
| Type | Wire encoding |
|------|---------------|
| Word16 / Word32 | big-endian, 2 / 4 bytes |
| ByteString (shortString) | 1-byte length + bytes (max 255) |
| Large | 2-byte big-endian length + bytes |
| Bool | `'T'` (true) / `'F'` (false) |
| Maybe a | `'0'` = Nothing, `'1'` + smpEncode a = Just |
| tuple (a,b,…) | plain concatenation of fields |
| list [a] | 1-byte count + items |
| Tail | rest of the buffer, no length prefix |

## Block framing (SMP)
- Block size 16384. Block = `u16 len` + content + `'#'` padding to 16384.
- Command batch inside a block = `u8 count` + per item `Large(transmission)`.

## Handshake blocks (after TLS, ALPN `smp/1`)
- Server hello: `u16 minVer | u16 maxVer | short sessionId | authPubKey…`
- Client hello: `u16 v | short keyHash(32 raw bytes) | authPubKey (v>=7: Nothing -> EMPTY zero bytes, NOT '0') | proxyServer (v>=14: Bool 'T'/'F') | clientService (v>=16: Maybe '0'/'1')`. v17 example: `0011 <short kh> 46 30`.
- keyHash = SHA-256(full X.509 cert DER), base64url in `smp://<keyHash>@host`.

## Transmission (RawTransmission) — wire layout for a normal client, v≥7
`authenticator (shortString) | serviceSig (Maybe '0'/'1', present ONLY when authenticator is non-empty — send '0') | corrId (shortString) | entityId (shortString) | command (Tail)`.
`sessId` is omitted on the wire when `implySessId` (v≥7). Unauthenticated PING: `short("") | short(24B corrId) | short("") | "PING"` = `00 18 <24B> 00 50494e47` (no serviceSig byte). Signed command: authenticator = raw 64-byte Ed25519 sig as shortString, then `'0'` serviceSig, then corrId/entityId/command. Signature is over `short(sessionId) | short(corrId) | short(entityId) | command`.

## Broker messages (server→client)
- `IDS <short rcvId> <short sndId> <short srvDhPubKey SPKI DER>` — queue created.
- `SOK <maybe>`, `OK`, `ERR <text>`, `PONG`.
- `MSG <short msgId(24B)> <Tail encBody>` — **body is the raw Tail, not length-prefixed.**
- `NID <short ntfId> <short srvNtfDhPub SPKI DER>` — notifications enabled.
- `NMSG <24B RAW nonce, no length prefix> <short encMeta>` — pushed to NSUB connection on SEND with notify flag.

## Message bodies (e2e encryption layer, verified against Server.hs/Crypto.hs v6.5.0 AND a live smp-server)
- Server wraps a delivered message: `EncRcvMsgBody = cbEncryptMaxLenBS rcvDhSecret (cbNonce msgId) (encodeRcvMsgBody msg)`.
- This is NaCl **crypto_box**, not secretbox: the XSalsa20 key is `HSalsa20(rcvDhSecret, 0^16)` (crypto_box_beforenm), where `rcvDhSecret = X25519(rcvDhPrivKey, srvDhPubKey)` = `dh' rcvDhKey privDhKey`. simplex's `xSalsa20` implements it as `XSalsa.initialize 20 secret (zero16 <> iv0)` + `XSalsa.derive state0 iv1` with `(iv0,iv1) = splitAt 8 nonce` — equivalent to beforenm + standard XSalsa20-Poly1305. In Rust: `box_key = hsalsa20(shared, [0;16])` (hand-rolled HSalsa20, verified against `nacl.bindings.crypto_box_beforenm`), then `XSalsa20Poly1305::new(box_key)` with the 24-byte nonce. In Python: `nacl.public.Box(PrivateKey(rcv_priv), PublicKey(srv_pub)).decrypt(enc, nonce=msg_id)` — plain `SecretBox(raw_dh)` does NOT match.
- nonce = `cbNonce msgId` = first 24 bytes of msgId (msgId is 24 bytes). Wire layout = `tag(16) || ciphertext` (`cryptoBox` emits `BA.convert tag <> c`).
- Plaintext (decrypt + unpad) = `rcvMeta(10 bytes) <> msgBody <> '#' pad`, where `rcvMeta = smpEncode(msgTs, msgFlags, ' ')` = `msgTs` Int64 big-endian (8 bytes, epoch seconds) + `msgFlags` one byte ('T'/'F') + `' '` (0x20). `encodeRcvMsgBody` uses `unsafeMaxLenBS` — the meta is NOT actually padded to 16 bytes despite the `MaxLenBS 16` type; verified by live hex dump vs smp-server v6.5.0.17: `000000006af47dbf 54 20 "hello…"`. So assert `plain[10..] == sent_body`.
- Rust AEAD call site: crate `xsalsa20poly1305 = "0.9"` takes the NaCl `tag||ciphertext` order natively — pass bytes through WITHOUT reordering to `ct||tag` (verified: raw order decrypts, reordered fails MAC).
- Verified live against smp-server v6.5.0.17: a delivered MSG decrypted to the sent body via Box + msgId nonce; DH shared secret verified byte-identical against OpenSSL X25519; full command cycle green with EMPTY sessionId in signatures.

## Interop debugging recipe (dump-vector method)
1. Make the client dump every raw 16384-byte block (one hex line each) and, on any decrypt/parse failure, a JSON vector `{msg_id, enc, dh, rcv_priv, srv_der}`.
2. Re-parse the block in Python: strip `u16`+`'#'` block pad, read `u8 count`, then per item `Large` transmission; split a transmission as `short auth [,'0' serviceSig if auth non-empty] | short corr | short ent | command tail`; for `MSG`, `short msgId` then body = rest of command.
3. Try decryption in Python across key/nonce candidates (Box vs SecretBox, msgId vs zeros) — if Python opens it but the client doesn't, the client's crypto/framing is wrong, not the server's.

## Keys in commands
`RcvPublicAuthKey` (APublicAuthKey) and `PublicKeyX25519` encode as **SPKI DER** (X.509 SubjectPublicKeyInfo, 44 bytes for Ed25519/X25519) wrapped in a shortString — not raw 32-byte keys. Raw 32-byte keys make the server answer `ERR CMD SYNTAX`.

## Commands (client→server, v17)
- Wire command = tag string + params, e.g. `PING`; `NEW <short rcvAuthKey SPKI> <short rcvDhKey SPKI> <auth_ Maybe '0'/'1'> <subMode 'S'|'C'> <queueReqData Maybe> <ntfCreds Maybe>` (4 trailing fields at v>=17); `SUB`; `ACK <short msgId>`; `SEND <Bool flag> <space> <Tail msg>`; `DEL`; `OFF`; `GET`.
- Notifier commands: `NKEY <short ntfKey SPKI> <short rcvNtfDhKey SPKI>` (recipient-signed, entity=rcvId) → `NID`; `NSUB` (notifier-key-signed, entity=ntfId) → `SOK`; `NDEL` (recipient-signed, entity=rcvId) → `OK`.
- `NMSG` encrypted meta: `encMeta = crypto_box(rcvNtfDhSecret, nonce, pad(NMsgMeta, 128))` → 144 bytes on the wire as shortString. `NMsgMeta = short(msgId) <> msgTs Int64 BE`. `rcvNtfDhSecret = X25519(srvNtfPriv, rcvNtfDhPub)` from the NKEY/NID exchange.
- Server `checkCredentials`: `PING` needs no auth and no entityId; `NEW` needs a signature authenticator and an EMPTY entityId; `SUB`/`ACK`/`DEL` need entityId (queue id) + signature; `SEND` needs entityId, signature optional.
- Signed transmission: authenticator = raw 64-byte Ed25519 signature as shortString, followed by a `'0'` serviceSig byte, then corrId/entityId/command; signature is over `short(sessionId) | short(corrId) | short(entityId) | command` (sessionId read from the server hello).

## Proxy commands and hello-parsing rule
See `references/smp-proxy-and-hello-parsing.md` (PRXY/PKEY/PFWD/RFWD/PRES/RRES layout + two-layer nonces; zero-byte `authPubKey=Nothing` peek rule for v>=7).

## Version facts observed against smp-server v6.5.0
- Server hello range was `min=6, max=18`. The hello may carry a sessionId, but the wire `sessionIdentifier` is `""` (spec, v≥7) and signatures with EMPTY sessionId were accepted live — do not require a 32-byte sessionId in `authorized`.
- Negotiate a client version within `[min, max]` of the server hello.
