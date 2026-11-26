# Agent-envelope receive invariants (SMP agent layer over queues)

Rules for the receive path of agent frames (`AgentMsg`) inside SMP queue messages. Generalized from external-audit findings U-01/C1 (E2E downgrade bypass) and U-12/H6 (queue wedge); applies to any implementation of this wire protocol, not to one commit. NOTE: `simplex-smp-wire-protocol/SKILL.md` is at its char limit, so this file carries its own pointer — link it from SKILL.md's references list when the file is next split by the curator.

## Fail-closed envelope rule (downgrade/forgery)

- Once the receiving agent has an E2E ratchet, message-carrying frames (`AgentMsg::Msg`, `AgentMsg::Rcvd`) are accepted ONLY from an `agentMsgEnvelope::Msg` ("M" tag) that decrypts successfully through the ratchet.
- A raw legacy frame, or a `Confirmation` ("C")/`ConnInfo` envelope, carrying `Msg`/`Rcvd` in an established session is a forgery: anyone who knows `snd_id` (it travels in the invitation link) can SEND a valid transport-level box to the queue, so plaintext content must never be trusted as a peer message. Drop it and ACK it.
- Key the rule on the frame TYPE (`Msg`/`Rcvd`), never on "raw frame while ratchet exists" alone — see the handshake nuance below.

## Handshake frames stay raw — the nuance that bit once

- Pre-ratchet handshake frames (`Hello`, `ConnInfo`, `ConnInfoReply`) travel as RAW frames by design, and this stays true even when the LOCAL ratchet is already initialized: the initiator initializes its ratchet immediately after sending `Confirmation`, while the joiner's `Hello` reply still arrives raw. Dropping raw frames wholesale in an established session therefore drops the peer's HELLO and stalls the handshake (observed as a socket EAGAIN timeout in `recv`). Accept raw frames whose parsed type is a handshake type; reject only raw/foreign-envelope frames carrying `Msg`/`Rcvd`.

## Anti-wedge ACK policy

- `SUB`/`GET` redeliver the queue head, so ONE permanently-invalid inbound message wedges the queue forever if left unACKed. Rule: classify every inbound MSG, then ACK it — after successful decode+delivery, or after classifying it as permanently invalid (transport-decrypt failure, ratchet-decrypt failure — safe to drop because ratchet decrypt is transactional and commits no state on failure, forged envelope per the rule above, unparseable frame on an authenticated channel). Never propagate a decode error to the caller without ACKing first.
- ACK via `send_only`, not `request` — a `request` in the receive loop swallows a concurrently pushed MSG block.
- A block may carry several MSG frames: ACK and buffer ALL of them, hand out one by one (a `return` after the first loses the rest).

## Single decode path

- All receive paths (`recv_agent`, `recv_agent_all`, chat-level recv) must share ONE `decode_incoming(&mut self, pt)` helper. Copy-pasted decode loops drift independently — that drift is what produced ACK-before-decrypt (message lost on any ratchet error) and first-MSG-only returns.

## Regression-test recipe (RED on vulnerable code)

Spin a local plain engine, build an established E2E pair (create_contact → join_contact → accept_contact → await_hello), then inject into the peer's queue with a plain `Command::Send` to `peer_snd_id` (a queue without `snd_auth` accepts anyone holding the link): (a) a raw `Msg` frame, (b) the same frame wrapped in a `Confirmation` envelope, (c) a `Msg` envelope with garbage ciphertext. Assert `recv_agent` skips all three and returns only the real message sent afterwards, and that a fresh `SUB` shows the garbage was ACKed (no redelivery). On vulnerable code (a)/(b) are delivered as genuine peer messages and (c) wedges the queue — the test fails there, passes after the fix.
