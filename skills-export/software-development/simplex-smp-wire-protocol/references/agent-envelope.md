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
- Official client uses the **X448** ratchet; ours is PQDR (X25519+SNTRUP761) —
  ciphertext is not cross-decodable. Stock-app interop still requires X448.
- `agentInvitation` connReq must be the URI text of the official connection link
  (available via `agent_link`).
