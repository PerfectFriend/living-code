## Proxy commands (client↔router↔router, v20 shape; implemented in simplex-rs proxy.rs)

| Direction | Command | Wire |
|---|---|---|
| client→proxy | `PRXY` | `PRXY <short host> <short port> <maybe auth>` → `PKEY <short proxySessId> <u16 vMin> <u16 vMax> <short destSessionPub SPKI DER>` |
| client→proxy | `PFWD` | `PFWD <u16 version> <short clientEphPub SPKI DER> <Tail clientEnc>`, entityId = proxySessId, corrId = command corrId, unsigned |
| proxy→dest | `RFWD` | `RFWD <Tail outerEnc>`, entityId empty, unsigned |
| dest→proxy | `RRES` | `RRES <Tail rresEnc>` |
| proxy→client | `PRES` | `PRES <Tail clientEncResp>`, corrId = original PFWD corrId |

Layering and nonces (self-consistent simplex-rs scheme; spec uses corrId+1 for the RRES nonce — we use `reverse(cbNonce(rfwdCorr))` on both hops, documented deviation):
- client layer: `clientEnc = crypto_box(DH(clientEphPriv, destSessionPub), cbNonce(pfwdCorr), pad(innerTransmission, 16226))`; response decrypted with nonce `reverse(cbNonce(pfwdCorr))`, then unpad → inner transmission.
- proxy layer: `fwd = short(pfwdCorr) <> u16 version <> short clientEphPub <> clientEnc` (raw tail); `outerEnc = crypto_box(sessSecret, cbNonce(rfwdCorr), fwd)` — NO padding on the proxy hop.
- `sessSecret = X25519(proxyEphPriv, destSessionPub)` from the proxy↔dest hello exchange (proxy sends `authPubKey = Just <ephPub SPKI>` in its client hello, `proxyServer = 'T'`).
- dest: `rresEnc = crypto_box(sessSecret, reverse(cbNonce(rfwdCorr)), short(pfwdCorr) <> clientEncResp)` where `clientEncResp = crypto_box(clientSess, reverse(cbNonce(pfwdCorr)), pad(responseTransmissions, 16226))` and `clientSess = X25519(destServerEphPriv, clientEphPub)`.
- Deviation from spec: plain-mode hello has empty sessionId, so the proxy generates a random 24-byte proxy session id and reports it as PKEY sessionId / PFWD entityId.

## Single-forwarded-transmission rule (relay forwards)

Upstream relays refuse a forward whose payload carries more than ONE transmission ("only allowing single forwarded transmissions"). A relay that executes every transmission inside a forwarded payload therefore lets a peer batch two commands (e.g. two PINGs) into one forward — a request upstream rejects, and a behaviour our own relay would silently allow.

- Enforce it in the relay: the accepted forward payload is exactly one transmission, with ONE documented exception — the onion pair `[PRXY, PFWD]`.
- The refusal must travel INSIDE the forwarded response (`either (Just . ERR) id`), not as a transport-level error: an error that never reaches the peer surfaces on the client as a bare EOF and hides the cause.

## Parsing rule for optional Maybe-in-hello fields
For v>=7, `authPubKey = Nothing` encodes as ZERO bytes (`maybe "" smpEncode`). A decoder must peek: consume `'0'`/`'1'` as a Maybe tag only if the next byte is literally `'0'` or `'1'`; otherwise the field was absent and the next byte belongs to `proxyServer`.

## Onion routing over proxy chains (simplex-rs `src/onion.rs`, v0.91)

Design: the client opens ONE connection to R1 and writes ONE block whose wires are nested layers. Layer *i* = `secretbox(DH(eph_i, pub_of_next_hop), cbNonce(corr_i), pad(blockContent, budget_i))`. An inner block is `[Proxy{next_addr}, Pfwd{version, command_key=SPKI(eph_i pub), enc=inner, entity=EMPTY}]`; the innermost plaintext is a block containing the real transmission to the destination queue. Rules that make it work:

- **Stable per-engine server eph**: the server-hello `authPubKey` must be the SAME key on every connection (`ServerState.eph_secret/eph_pub`, rebuilt via `x25519_from_secret`). With a per-connection eph, the pub a hop reports in one hello does not match the DH key on the actual proxied connection and the client layer fails (`RFWD client-layer decrypt failed`).
- **Empty-entity Pfwd**: an inner `Pfwd` with `entityId = ""` binds to the proxy session the preceding inner `Proxy` just opened on that connection (`ConnCtx.last_proxy`, shared into the RFWD dispatch ctx) — the client never learns intermediate proxy_ids.
- **Shrinking pad budget**: each nesting level adds ~150–200B of wire overhead (proxy wire + pfwd framing + 16B AEAD tag). Budgets MUST decrease toward the inner layers (outermost largest, e.g. `budget_i = PROXIED_T_LEN - 256*(i+1)`); padding every layer to the full PROXIED_T_LEN overflows at the next level up (`EncodeError: pad overflow`).
- **Chunked response batches**: responses to a multi-wire block (e.g. `[PKEY, PRES]`) can exceed one 16384B block — the server MUST greedy-chunk response batches into as many blocks as fit (same rule as push batches); a single `encode_block(responses)?` kills the connection on overflow. The onion client reads blocks until a `PRES` arrives (small bound).
- **RFWD inner-payload disambiguation**: after unpad, try `decode_block_raw` FIRST and accept only if every wire parses as a transmission AND the wires consume the content exactly (`1 + Σ(2+len) == content.len()`); otherwise fall back to a single `decode_transmission`. Trying single-wire first misparses block content (the count byte folds into the authenticator) and "succeeds" with garbage command bytes.
- **Response key direction**: the outer `PRES` the client receives is encrypted by the FIRST relay that peeled the outermost client layer (hops[1], or the dest for a single hop) — decrypt with `DH(eph_0, hops[1].pub)` and nonce `reverse(cbNonce(corr_0))`, NOT with the destination key.
- **Nested PRES size**: an inner response may itself carry a PRES and exceed PROXIED_T_LEN — the RFWD response pad must fall back to minimal padding (`pad(inner, inner.len()+2)`); `unpad` reads the embedded u16 length, so any size round-trips.
- Debug: `SMP_DEBUG=1` makes engine threads log connection errors (`[engine] conn error: …`); without it a server-side `?` silently closes the connection and the client sees bare EOF / `failed to fill whole buffer`.

- **Multi-wire inner RESPONSES are block-framed**: when an RFWD dispatch yields >1 response wire (e.g. `[PKEY, PRES]`), the concatenated payload MUST be `encode_block_raw(&resp_wires)`; a single response stays a raw transmission (legacy single-hop shape). Reason: a transmission's command is a Tail field, so raw-concatenated transmissions are ambiguous — `decode_transmission` parses only the FIRST wire and silently drops the rest (this silently ate the inner PRES in 2-hop). The client unwraps with block-first + exact-consumption validation, single-transmission fallback.
- **Response pads shrink per hop on the way out**: the RFWD response pad budget = the request's padded length − 256B per nesting level (minimal-pad fallback `pad(inner, inner.len()+2)`), symmetric to the request-side budgets — a full-size response pad overflows the enclosing client layer (`EncodeError: pad overflow`).
- **Recursive PRES unwrap**: the client stores `layers: Vec<(secret, corr, target_pub)>` at build time and unwraps response layers outermost-first, decrypting each PRES with `x25519_dh(secret_i, target_pub_i)` — NOT with a single fixed key.

Status: 1-hop and 2-hop onion round-trips GREEN (`tests/onion.rs`: 1-hop PING, 2-hop SEND→MSG→ACK through R1→R2→dest, wrong-hop-key negative).
