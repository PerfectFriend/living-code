# Official agent message envelope (smp-rs, G13 part 1)

Implemented in `src/agent_envelope.rs`. Reference: simplexmq 7.0.1.0
`Agent/Protocol.hs:833-861`; `currentSMPAgentVersion = VersionSMPA 7` (:325),
`duplexHandshakeSMPAgentVersion = 2` (oldest accepted).

## Wire shape

```
decryptedSMPClientMessage = agentConfirmation / agentMsgEnvelope / agentInvitation / agentRatchetKey
agentVersion = Word16 BE (2 octets)
agentConfirmation = agentVersion %s"C" ("0" / "1" sndE2EEncryptionParams) encConnInfo
agentMsgEnvelope  = agentVersion %s"M" encAgentMessage
agentInvitation   = agentVersion %s"I" connReqLength(Word16) connReq connInfo
agentRatchetKey   = agentVersion %s"R" rcvE2EEncryptionParams ratchetKeyInfo
```

## Rules

- Envelope = `[u16 BE version][1 type char][payload]`.
- Version range enforced on decode: `2 <= v <= 7` (reject newer — no silent downgrade).
- `"C"` with pq flag `1`: e2e params are self-delimiting (our PQDR binary form);
  split boundary = `Reader.pos` after `pq::decode_e2e_ratchet_params`.
  Helper: `agent_envelope::split_e2e_params(buf) -> (params, tail)`.
- `"I"`: connReqLength is Word16 BE; connInfo is the tail (may be empty).
- Inner payload of `"M"` is `agentMessage = %s"M" agentMsgHeader aMessage`
  (already implemented as `agent::encode_agent` / `parse_agent`).

## Still open for full phone interop (G13 remainder)

- Envelope payload is now PQDR-encrypted at FRAME level (G13 part 4,
  `Agent::encrypt_frame`): `send_msg`/`flush_outbox`/`send_rcvd` ratchet-encrypt the
  whole inner agentMessage and put the ciphertext as the `"M"` envelope payload;
  `recv_agent`/`chat::recv_text` decrypt after unwrapping. Fail-closed kept:
  e2e on + no ratchet => error, never plaintext.
- HELLO stays a RAW pre-ratchet frame (our ratchet initializes after HELLO; the
  official client initializes from link e2e params before HELLO, so its HELLO is
  encrypted inside "M"). Documented transition state.
- X448 (RFC 7748) is implemented in `src/x448.rs` (RustCrypto `x448`, pinned): keypair/DH/SPKI,
  golden vector cross-checked against OpenSSL; the key travels in the invitation
  (e2e blob wrapper `"SMPR1"`) and in connInfo JSON; both sides derive the same
  shared secret (proved by the duplex e2e test). **Still missing: the X3DH ratchet
  state machine** — until then our ciphertext is not decodable by the stock app.
- The official ratchet runs over BOTH DH algorithms (simplexmq's ratchet test suite
  drives `SX25519` and `SX448` variants), while our `PqdrRatchet` is X25519-only:
  generalise the DH algorithm to an enum (`X25519 | X448`) with a variable-length
  public key in the header before claiming stock-client interop.
- `agentInvitation` connReq must be the URI text of the official connection link
  (available via `agent_link`).

## X448 gotchas (RustCrypto `x448`) — verified, do not re-derive

- Use RustCrypto `x448` (`=0.14.0-pre.12`, feature `static_secrets`), NOT `cx448` 0.1.1:
  cx448 pins `crypto-bigint ^0.5.5`, which is affected by RUSTSEC-2026-0387
  (secret-dependent branches in constant-time arithmetic; fixed in crypto-bigint
  >= 0.7.6), and cx448 has no release carrying the fix. RustCrypto `x448` pulls
  crypto-bigint 0.7.11 instead. Pin the version exactly — the crate is still 0.x
  pre-release and its API moves.
- API mapping used in `src/x448.rs`:
  - `x448::StaticSecret::from([u8; 56])` clamps per RFC 7748 (clear the two low
    bits of byte 0, set the high bit of byte 55);
  - `x448::PublicKey::from(&StaticSecret)` performs the base-point multiplication;
  - `x448::PublicKey::from_bytes(&[u8])` returns `None` for a wrong length or a
    LOW-ORDER point — use it to reject the all-zero peer key;
  - `StaticSecret::diffie_hellman(&PublicKey) -> SharedSecret`, `.as_bytes() -> &[u8; 56]`.
- Keep raw scalars clamped yourself if you hold them outside the crate:
  `k[0] &= 252; k[55] |= 128` (X448 rules — NOT the X25519 ones).
- SPKI for X448 (id-X448 = 1.3.101.111, OID `2b 65 6f`):
  `30 42 30 05 06 03 2b 65 6f 03 39 00 <56 bytes>` = 68 bytes total.
- `crypto::parse_spki` only handles 32-byte X25519/Ed25519 keys — parse X448 SPKI
  separately.
- After ANY X448 dependency change, re-run the OpenSSL golden-vector test: the
  `python cryptography` X448 public key and shared secret must match byte-for-byte,
  otherwise the scalar/point convention differs silently.

## Our e2e-params blob wrapper

The invitation carries our e2e params as a self-describing blob:
magic `"SMPR1"` + u16 BE length of the PQDR params + PQDR params + u8 has-X448 flag
(+ u16 BE length + X448 SPKI when the flag is 1).
A blob WITHOUT the magic decodes as raw PQDR params with no X448 key — keep that
fallback so links minted by older builds still parse.

## Adding a public module in this repo (invariant)

`tests/public_api.rs` enforces that every `pub mod` in `src/lib.rs` has a caller
outside its own file and outside `src/lib.rs` (it counts `module::` mentions across
`src/` and `tests/`). A new module therefore needs a real consumer in the same
change — wire it into the production path, not a test-only usage.
*Why:* the crate promises a public surface; a `pub mod` nobody reaches is a promise it
does not keep (the rule that caught the dead `async_client` / `reconnect` modules).
For `x448` the consumer is the agent flow itself: `create_contact` puts the X448
public key into the invitation's e2e blob, `join_contact` / `accept_contact` exchange
it and both sides derive the same shared secret.
