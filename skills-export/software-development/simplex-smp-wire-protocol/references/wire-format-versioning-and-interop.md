# Wire/snapshot format versioning + live interop verification

Rules for evolving binary wire/snapshot formats in this crate and verifying interop. Class-level: applies to every serialized format (ratchet snapshot, broker frames, handshake blocks), not to one format change.

## Versioned binary formats

- Any change to a serialized format gets a leading version byte; `restore` branches on it and stays able to read legacy blobs. Legacy detection must be unambiguous: a legacy blob starts with a u32 length whose high byte is 0 for any sane field, so `first_byte == 2` reliably tags the new version.
- Change encode, decode, snapshot AND restore in ONE patch. A field written on one side and not read on the other compiles clean and fails only at runtime (observed: snapshot omitted `dh_s.public` → restore misaligned → "short snapshot"/AUTH failure on the very next decrypt).
- The only reliable catch is a roundtrip test: encrypt → snapshot → restore → decrypt continues the chain, plus a legacy-blob restore test. Fresh-state unit tests never exercise the misalignment.
- Algorithm-tagged headers (SPKI carrying X25519 vs X448): accept both, reject a peer of the other alg explicitly, and reject low-order public keys via the contributory DH check — never raw DH without contribution verification.
- Binding extra data (AD) into the message key needs a wire-visible version bump (e.g. `PQDR_VERSION_AD`) so receivers can tell bound frames from legacy; add a tamper test (flip one header byte → decrypt must fail).

## SMP version negotiation

- Negotiated version = `min(client_max, server_max)` when the client and server ranges overlap, else fail-closed (`None`). Read it from the server hello's `(min, max)` and store on the client struct (`negotiated_version`).
- Extending a handshake return tuple means updating EVERY destructuring/constructor site in the same patch; run `cargo check` immediately after — a missed site surfaces as E0308 far from the edit.

## Live interop verification

- When network is available, run `scripts/live_interop.sh` against public relays (CA-pinned) after any transport/handshake change: SMP version sweep, XFTP PONG, NTF PING→PONG. Record the result in the audit doc. CI keeps this as a local script until Docker runners exist — the local green run is the evidence, not the CI badge.
- A proxy probe against a public relay answered `ERR CMD SYNTAX` is the expected result (proxy disabled server-side), not a failure.

Note: this file is not yet linked from SKILL.md — SKILL.md is at the 100KB patch limit and needs a curator split; link this reference from the top references list when that happens.
