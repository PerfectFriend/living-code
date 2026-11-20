# SMP agent protocol v7..v20 — byte-level reference

Derived by reading the Haskell reference implementation of simplexmq
(`src/Simplex/Messaging/{Protocol,Transport,Crypto}.hs`, `Agent/Client.hs`).
When the spec markdown and the implementation disagree, the implementation wins.
A local checkout of that source is usually available under `~/xftp-research/simplexmq`
or `~/simplex-fork-work/simplex-chat` — read it instead of guessing.

## Source map (where each rule lives)
| Question | File / symbol |
|---|---|
| command encode/decode, response parsing | `Protocol.hs` — `instance ProtocolEncoding … (Command p)` |
| version constants | `Transport.hs` — `authCmdsSMPVersion` … `namesSMPVersion` |
| handshake (client/server), block crypto | `Transport.hs` — `smpClientHandshake`, `smpServerHandshake`, `tPutBlock`, `tGetBlock`, `blockEncryption` |
| crypto primitives, padding | `Crypto.hs` — `cryptoBox`, `sbEncrypt_`, `pad`/`unPad`, `hkdf`, `sbcInit`, `sbcHkdf`, `cbAuthenticate` |
| message envelope, queue crypto | `Agent/Client.hs` — `agentCbEncrypt`, `sendConfirmation`, `decryptSMPMessage` |

## Version constants
`authCmds=7`, `sndAuthKey=9`, `encryptedBlock=11`, `shortLinks=15`, `serviceCerts=16`,
`newNtfCreds=17`, `clientNotices=18`, `rcvService=19`, `names=20`; client max = 20;
legacy server range = 6.

## Transmission (wire)
`authenticator(short) | [serviceSig '0' if authenticator non-empty] | corrId(short, 24B) | entityId(short) | command(tail)`
The wire omits sessionIdentifier for v≥7 (`implySessId`), but the SIGNED bytes include it:
`tForAuth = short(sessionId) | short(corrId) | short(entityId) | command`.
`sessionId` = tls-unique (TLS 1.3 Finished) and equals the value the server sent in its hello.

## Authorization
* Ed25519: `signature = Ed25519sign(tForAuth)` — 64 bytes raw in `authenticator`.
* Deniable (SX25519): `authenticator = crypto_box(sha512(tForAuth), nonce=corrId)` — 80 bytes
  (64 + 16 tag), key = DH(server session pub, client priv), tag FIRST.

## Commands
```
NEW <rcvAuthKey> <rcvDhKey> <basicAuth> <subMode> [queueReqData] [ntfCreds]
SUB | GET | DEL | OFF
ACK <msgId>
KEY <senderAuthKey>        (v<9)
SKEY <senderAuthKey>       (v9+, sent by the sender to secure its own queue)
SEND <T|F> <envelope>
```
`NEW` tail per version:
* v<9: `basicAuth?` (old style `'A' + short(pw)`) + `subMode`
* v9-14: `basicAuth? ('0'/'1'+short)` + `subMode` + `senderCanSecure ('T'/'F')`
* v15-16: `basicAuth?` + `subMode` + `queueReqData (Maybe '0'/'1')`
* v17+: `basicAuth?` + `subMode` + `queueReqData` + `ntfCreds (Maybe '0'/'1' + 2 keys)`

`queueReqData = Nothing` ⇒ contact queue ⇒ sender cannot secure ⇒ `SEND` carries an EMPTY
authenticator. Messaging mode requires `queueReqData = M` **and** a sender `SKEY`.

## Responses
```
IDS <rcvId> <sndId> <srvDhKey> [queueMode] [linkId] [serviceId] [srvNtfCreds]
MSG <msgId> <encBody tail>
SOK | OK | ERR <reason> | PONG
```
`MSG` body is the raw tail of the command (NOT length-prefixed).

## Message envelope (client layer)
```
u16 version | Maybe(e2ePubKey X509 SPKI) | 24-byte nonce | body
```
* body = secretbox(key=DH secret, nonce, plaintext=`pad(msg, 16000)`) → 16016 bytes
* confirmation variant: plaintext padded to 15904, and the header carries the sender's
  X25519 public key (SPKI) so the recipient can derive the same DH secret
* server wrapping: `rcvMeta` = `ts(Int64 BE, 8) | flags(1) | ' '(1)` followed by the
  envelope; the whole thing is padded to `MaxRcvMessageLen + 2 = 16106` before the
  server-side secretbox (nonce = msgId).

## Padding
`pad(msg, L) = u16(len) | msg | '#' * (L - len - 2)`; `unPad` reads the u16 length.
Applied to: message bodies (16000 / 15904 / 16106), transport blocks (16368 before the
block secretbox), block content (16384 for the unencrypted path).

## Transport block encryption (v≥11)
```
sessionSecret = DH(server session X25519 pub, client ephemeral X25519 priv)
ck1, ck2      = HKDF-SHA512(salt=sessionId, ikm=sessionSecret, info="SimpleXSbChainInit", 64)
per block:    out = HKDF-SHA512(salt="", ikm=ck, info="SimpleXSbChain", 88)
               ck' = out[0..32], key = out[32..64], nonce = out[64..88]
wire block    = secretbox(tag||ct, key, nonce, pad(batch, 16368))   # 16384 bytes
```
Client sends with ck2 and receives with ck1 (server: snd=ck1, rcv=ck2).

## Server session key (cert chain)
Server hello (v≥7): `u16 min | u16 max | short sessionId | certChain | large signedObject`.
`certChain` = `count(1) * [u16 length + x509 DER]` — keep the length prefixes when splitting it;
the chain is leaf-first, CA (identity) cert last.
`signedObject` = DER `Signed`:
`SEQUENCE { SEQUENCE( X25519 SPKI 44B ), SEQUENCE( OID Ed25519 ), BIT STRING( 64B signature ) }`.
The SPKI (`302a300506032b656e032100` + 32B) is the server's session public key; the signature is
Ed25519 made with the LEAF certificate key.

**The signed bytes are the SPKI wrapped in one extra SEQUENCE (46B), not the bare 44B SPKI.**
crypton-x509 (`Data.X509.Signed.objectToSignedExact`) signs
`objRaw = encodeASN1' DER (Start Sequence : toASN1 object …)` — an extra `Start Sequence`
around the object's own encoding. Verifying over the bare SPKI always fails the MAC.
Test the candidate forms in one shot instead of one per round:
`openssl pkeyutl -verify -pubin -inkey leaf_pub.pem -rawin -in <msg> -sigfile sig.bin`
(or Python `cryptography`); `scripts/smp_signed_key_probe.py` automates it against a live server.
Extract the SPKI, verify the signature against the leaf cert, then derive the session secret.

## Key encodings
* Ed25519 SPKI: `302a300506032b6570032100` + 32 bytes
* X25519 SPKI:  `302a300506032b656e032100` + 32 bytes
* keyHash (address pinning) = SHA-256 over the identity/CA certificate DER — the LAST cert of the
  chain (for a single-cert chain: that cert itself), base64url without `=`. It equals the
  `Fingerprint:` the server prints on start; compare against that, not against the leaf cert.

## AMsgType codec (agent messages inside the `'M'` envelope) — live-verified against smp6.simplex.im:5223 (all 8 types roundtrip, `AGENT INTEROP OK`)

Envelope: `agentMessage = 'M' | agentMsgId (Int64, 8B BE) | prevMsgHash (shortString, 32B) | aMessage`.
`aMessage` tags (AMsgType in `Agent/Protocol.hs`):

```
HELLO   = "H"
A_MSG   = "M" | userMsgBody (tail bytes)
A_RCVD  = "V" | count(1B) * msgReceipt ; msgReceipt = agentMsgId(8B BE) | msgHash(shortString) | rcptLength(u16 BE) | rcptInfo
EREADY  = "E" | agentMsgId (8B BE)
A_QCONT = "QC" | sndQueueAddr
QADD    = "QA" | count(1B) * (newQueueUri | replacedSndQueue)
QKEY    = "QK" | count(1B) * (newQueueInfo | senderKey)
QUSE    = "QU" | count(1B) * (sndQueueAddr | primary 'T'/'F')
QTEST   = "QT" | count(1B) * sndQueueAddr

sndQueueAddr = smpRouter | senderId(shortString)
smpRouter    = hosts(count(1B) * shortString) | port(shortString) | keyHash(shortString, base64url of CA SHA-256)
newQueueUri  = clientVRange(u16 min | u16 max) | smpRouter | senderId(short) | dhPublicKey(short, X25519 SPKI DER) | queueMode ('M'/'C')
newQueueInfo = version(u16) | smpRouter | senderId(short) | dhPublicKey(short) | queueMode ('M'/'C')
replacedSndQueue = "0"/"1" | sndQueueAddr
senderKey    = shortString(Ed25519 SPKI DER)
```

Notes: there is NO `INV`/`ADR` agent message in v7..v20 — invitations are `smp://` connection-request URIs exchanged out-of-band; over SMP the connection is established via HELLO and rotated via QADD/QKEY/QUSE/QTEST. The relay treats agent bodies as opaque — it only checks SMP-level auth, so these frames are verified by roundtrip + local E2E decrypt, not by server-side semantics.

## Message-body key derivation — RESOLVED (KAT-proven, do not reopen)
`cryptoBox secret nonce s = secretbox(key = HSalsa20(secret, 0^16), nonce)` — the beforenm pre-layer is mandatory. Proven by a reconstruction of cryptonite's `xSalsa20` from its C core matching the crate's own KAT (`cryptonite-0.30/tests/XSalsa.hs`, vectorsCB) and libsodium `crypto_box` byte-for-byte; `secretbox(raw DH)` does NOT match the reference. Keep the permanent KAT (vector from `scripts/crypto_box_kat.py`) in the crate.
