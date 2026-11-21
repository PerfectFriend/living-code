# PQDR ratchet — KDFs and KEM state machine (from simplexmq `protocol/pqdr.md` + `src/Simplex/Messaging/Crypto/Ratchet.hs`)

Ground truth when implementing the post-quantum double ratchet: `simplexmq/protocol/pqdr.md` (algorithm + wire format) and `Ratchet.hs` (exact KDFs). The Haskell implementation wins over the markdown where they disagree.

## Exact KDFs (Ratchet.hs ~1166-1186)

`hkdf3 salt ikm info` = HKDF-SHA512(salt, ikm, info, 96 bytes) split into three 32-byte outputs (s1, s2, s3). `hkdf` = `H.extract salt ikm` (HMAC-SHA512 PRK) then `H.expand prk info n`.

- **Root step** — `rootKdf rk (dhOut || kemSS?) "SimpleXRootRatchet"` with salt = rk:
  `ss = dhBytes(DH(peerPub, ownPriv))` concatenated with the KEM shared secret (32B) when present, else DH only.
  Returns `(RK', CK, NHK)` = hkdf3(rk, ss, "SimpleXRootRatchet"). Used at init and at every DH ratchet step.
- **Chain step** — `chainKdf ck` = hkdf3("", ck, "SimpleXChainRatchet") → `(CK', MK, IV1||IV2)` (MK 32B message key, two 16B IVs). One step per message.
- **X3DH init** — `hkdf3 (64 zero bytes) dhs "SimpleXX3DH"` (line 514) — only for the initial SK, not the ratchet.

## Ratchet step with double PQ KEM (pqdr.md + Ratchet.hs `ratchetStep` ~1050)

On receiving a header with a NEW DH pub (dh_ratchet):
1. Skip receiving-chain message keys up to header.pn (max-skip guard: `rcNr + maxSkip < untilN` else `CERatchetTooManySkipped`).
2. KEM #2 (decapsulate): if header kemParams = `"A" ct pk`, `kemSS = PQKEM-DEC(ownKEM.sk, ct)`.
3. `state.DHRs = GENERATE_DH()`; `(RK', CKr', NHKr') = rootKdf(RK, DH(hdrDHRs, DHRs) || kemSS)`.
4. KEM #1 (new encapsulate): new `PQRs = GENERATE_PQKEM()`; `(ct', ss') = PQKEM-ENC(hdr.kem pk)`; `(RK'', CKs', NHKs') = rootKdf(RK', DH(hdrDHRs, DHRs') || ss')`.
5. Skip to header.ns, then one `chainKdf` for the message key.

KEM runs as "parallel ping-pong": two KEM agreements in flight at all times; the new (ct, own pk) goes into the NEXT sent header.

## Plaintext message header (pqdr.md wire format)

```
msgHeader = u16 maxVersion | dhPublicKey (u8 len + X509/SPKI DER) | kemParams | u32 prevMsgCount(pn) | u32 msgCount(ns)
kemParams = "0" | "1P" largeString(kemEncapsulationKey 1158B) | "1A" largeString(kemCiphertext 1039B) largeString(kemEncapsulationKey)
```

Outer envelope (spec): AES-256-GCM encrypted header under NHK + AES-256-GCM body under MK with AD = ratchetAD || encHeader; padded header fixed sizes 2310B (PQ) / 88B (no PQ), padding = u16 BE len + header + '#' fill. SNTRUP761 sizes: pk 1158, sk 1763, ct 1039, ss 32.

## Known deviations in our Rust crate (`src/pq.rs`, `src/pqdr.rs`)

- DH is X25519 (32B SPKI) instead of Curve448; KEM is SNTRUP761 via the `sntrup761` crate (`generate_key_from_seed`, `encapsulate_deterministic`, `decapsulate`).
- Hybrid secret at conn level: `kemHybridSecret = SHA3-256(dh || kem_ss)` (SNTRUP761.hs), used DIRECTLY as XSalsa20 key for kcb (no beforenm — `sbInit_`).
- Body AEAD is NaCl XSalsa20-Poly1305 (secretbox, mac||ct) with MK as key instead of AES-256-GCM; the message header is carried plaintext in our envelope instead of AEAD-encrypted — documented in docs/SECURITY.md as a deviation. The KDFs and KEM state machine match the spec exactly. Per-message nonce in our port = `IV1 (16B) || ns as u64 BE (8B)` — the 8-byte counter suffix must be `u64::to_be_bytes()`, a `u32` there panics on `copy_from_slice` length mismatch.

## Box auth / channel binding (v0.16, SMP queues over TLS)

- `authorized = sessionId | corrId | entityId | command`; X25519 queue authenticator = `secretbox(dhSecret, cbNonce(corrId), sha512(authorized))` = 80 bytes, where `dhSecret = DH(queueAuthPriv, serverEphPub)` and serverEphPub is the per-connection X25519 key in the server hello's authPubKey (Transport.hs `THAuthServer`). Server verifies with `cbVerify queueAuthPub serverEphPriv (cbNonce corrId) authenticator authorized` (Crypto.hs `cbVerify` = `cbDecryptNoPad (dh' k pk) nonce` == sha512(authorized)). `cbNonce(corrId)` = 16 zero bytes || corrId[0..8].
- Channel binding: client MUST assert serverHello.sessionId == its tls-unique; for TLS 1.3 tls-unique is EMPTY (RFC 5929) and plain TCP uses "" — so require empty, anything else is a MITM signal.

## Rust port pitfalls (learned implementing `src/pqdr.rs`)

- **Receiver init is NOT symmetric with sender init**: Bob's state starts with `ckr = None` and a placeholder `dh_r` (his own pub) — the FIRST received message performs the DH ratchet step (AdvanceRatchet) and creates the receiving chain. Initializing Bob with Alice's DH pub as `dh_r` skips the step and every decrypt fails with "no receiving chain".
- **Bob must init with the SAME KEM keypair Alice encapsulated to** (the one from his connection request). Generating a fresh KEM pair inside `init_receiver` makes KEM #2 decapsulate with the wrong dk → wrong root key → `AUTH` on the first message. Pass the existing keypair in, don't regenerate.
- **Test-ordering rule**: in a two-party ratchet test the receiver must `decrypt` the sender's first message BEFORE its own first `encrypt` — otherwise the sender's decrypt of that reply finds no receiving chain.
- **Nonce assembly panic**: `nonce[16..].copy_from_slice(&n.to_be_bytes())` panics when `n: u32` (4 bytes into an 8-byte slot) — cast to `u64` first. Same for `hdr.ns`.
- **Envelope length prefix**: `ratchetMsg = u16 hdrLen | header | body` — after decoding the header, the reader position is `2 + hdrLen`, not `hdrLen`; body starts at `b[2+hdrLen..]`. Off-by-2 here fails every decode with "header length mismatch".
- **Struct-literal move trap**: computing a derived value from a field (`kem_s.ek.as_ref()`) in the same literal that moves the field fails E0382 — bind it to a `let` first.
- `x25519_dh(secret, peer)` takes `&x25519_dalek::PublicKey`, NOT `&[u8;32]` — wrap raw bytes with `x25519_public(raw)`.
- **Proactive sender-side rotation (`rotate()`) — rk asymmetry (the big one)**: after a DH-ratchet step the two parties hold DIFFERENT root keys — the side that ratcheted stores `rk = RK''` (its send-chain root) while the peer still holds `RK'` (which becomes the peer's `rk` only after IT ratchets on our next header). Deriving `rotate()` from our own `rk` yields a send chain the peer cannot decrypt (AUTH). Rule: track `rk_peer` = the `RK'` of the last inbound ratchet; `rotate()` computes a fresh DH+KEM pair, `RK',CKs,NHKs = rootKdf(rk_peer, DH(newDHs, DHRr) || ss)` with `ss` from encapsulating against the peer's current KEM pk, stores `(ct, ss, newKemPk)` in `pending` so the next `encrypt()` header carries `"1A" ct pk`, sets `pn = ns; ns = 0`, and clears `rk_peer` (unknown until the peer answers — a second `rotate()` before any inbound message must ERROR, not reuse a stale root). `rk_peer` participates in snapshot/restore. Test: rotate mid-conversation after an inbound reply (so `dh_r`/`kem_r` are current), both directions keep decrypting.
- **Skipped-key memory cap**: `MAX_SKIP` bounds one chain epoch; add a global `MAX_SKIPPED_TOTAL` over the skipped vec with oldest-first prune, or many ratchet epochs let a peer grow memory without tripping the per-chain guard.

