# PQDR: proactive rotation has exactly ONE safe point

The double ratchet in this stack supports a proactive (out-of-band) rotation:
the sender rekeys its DH+KEM pair without waiting for the peer. That feature
is easy to get wrong in a way that silently breaks the session, so the rules
below are the contract.

## The rule

- **A proactive rotation must be built on the peer's CURRENT root, and the peer moves to a new root as soon as it sees a new DH key from us.** Our copy of the peer's root therefore goes stale the moment we send a message carrying a fresh DH key.
- **The one point where the peer's root is known to be current is the mirror point** — immediately after we mirrored the peer's ratchet step (i.e. right after decrypting a peer message that carried a new DH key). Anchor every automatic rotation schedule there, never in `encrypt()`: the counter of "messages sent since the last rotation" is only meaningful for the epoch that is ending.
- **Refuse a rotation on a stale peer root instead of deriving from it.** A stale-root rotation derives a key the peer cannot reproduce, so the next message fails authentication and the chain is silently corrupted — a loud error at the rotation site is the only safe behaviour, and the refusal must leave the conversation usable.
- **When a rotation happens right after a step, keep the chain length the step recorded** (the length of the chain being left). The rotation must not overwrite it with the now-zero counter of the new chain, or late messages of the old chain become undecryptable.
- **Count the epoch that is ending, not the counter after the step reset it** — a ratchet step ends the sending epoch, so the message count must be captured before the reset.

## Why it fails the obvious way

The ratchet's peer-root copy is written during the step that mirrors the peer's
step, and it is correct only until the peer ratchets again. The peer ratchets
when it sees a new DH key — that is, right after the message that carries our
freshly ratcheted key. So:

- rotate immediately after mirroring the peer's step → consistent;
- send more messages first → the peer ratchets → our copy is stale → a
  rotation now derives a key the peer cannot reproduce → authentication
  failure on the next message.

A rotation that works right after a handshake and fails after a burst of
traffic is this bug, not a flaky peer.

## Tests that pin it

- **The in-flight invariant**: a message encrypted BEFORE a rotation must still decrypt AFTER it (the receiver derives the old chain's skipped keys), and a message arriving beyond the reorder window must be refused with a clear, distinct error.
- **The stale-root refusal**: after sending a message carrying a new DH key, a manual rotation must fail with an explicit error, and the conversation must continue afterwards.
- **The schedule fires at the mirror point**: with a schedule of N messages, the DH key changes only after the peer answers (the mirror point), never on the Nth outbound message.
- **The reorder window is per-ratchet and configurable**, with the production default unchanged; a gap inside the window is accepted, a gap beyond it is refused.

## Related

- `references/supercop-kat-sntrup761.md` — the KEM-level KAT for the same
  ratchet (the KEM must be byte-compatible with the reference before any of
  the ratchet rules matter).
