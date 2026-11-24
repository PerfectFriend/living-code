# SMP audit-hardening invariants

Invariants that an external audit of this stack keeps hitting, and the regression
test that proves each one. Fix the invariant, not the instance.

## PQDR ratchet (`src/pqdr.rs`)

- **`decrypt` is transactional.** Work on a clone of the state, decrypt on the clone, and
  assign it back only after the AEAD tag verifies. A decrypt path that advances `ckr`/`nr`,
  rotates the DH/KEM keys or burns a skipped key *before* authentication turns one forged
  frame into a permanent desync of the conversation.
- **`encrypt` does not advance the sending chain when encryption fails** — same staged-copy
  rule; a failed encrypt that already bumped the counter silently skips a key.
- **Replay is rejected explicitly** (`ns < nr` → error) *before* any state change, and a
  replayed frame must not consume a skipped key.
- **A failed decrypt of a skipped-key frame leaves that key available** — the staged copy is
  discarded, so the skipped key is still there for the real frame.
- **Skip counters use `saturating_add`** — a `u32` counter that wraps silently reuses
  message keys.

## Server store (`src/store.rs`)

- **Three-state load.** `Ok(None)` = no file, `Ok(Some(st))` = loaded, `Err` = file present
  but unreadable. The error state must make the server **refuse to start**; it must never be
  collapsed into "fresh store", because the next mutation then overwrites the real state.
- **`save()` errors are reported**, never swallowed.
- **The store key is an explicit argument, or is read once at construction** — never per
  request, never from an env var read inside a library function.
- **Regression test:** a wrong key or a corrupt file must leave the file byte-identical and
  the engine unstarted.

## Agent / broker layer (`src/agent.rs`)

- **The broker's answer to SEND is checked:** `BrokerMsg::Err(...)` becomes an error return.
  Ignoring it reports success for a message the server rejected (quota, auth, size).
- **A server frame can carry several MSG items. ACK (remove) only what was delivered:**
  decode every item into a pending queue and hand them out one by one; never ACK a block
  while returning only its first item — the rest is deleted from the queue and lost.
- **Agent tests use a mock transport** implementing the transport trait, so error replies and
  multi-item blocks can be injected deterministically.

## Crypto helpers (`src/crypto.rs`, `src/pq.rs`, `src/xftp.rs`)

- **AEAD/KEM helpers return `Result`:** `secretbox_encrypt`, `raw_secretbox_encrypt`,
  `kcb_encrypt`, `kem_encaps`, `kem_decaps`, `encrypt_chunks`, `PqdrRatchet::encrypt`.
  A helper that maps an internal error to zero bytes or an all-zero shared secret produces an
  artifact that looks valid and can never be decrypted.
- **Changing one of these signatures touches many call sites:** census them first
  (`grep -rn '<fn>(' src/ tests/`), then let the compiler enumerate the rest.
- **No `unwrap`/`expect` in library code** — the gate script `scripts/check_no_unwrap.sh`
  scans the production prefix of every `src/*.rs`.

## Test patterns for audit regressions

- **Name the regression file after the finding class:** `tests/p0_<class>.rs`.
- **Prove the test catches the defect:** stash the fix (`git stash push -- src/<file>`), run
  the test, expect failure, restore. A test that only compiles against the new API cannot
  serve as that proof — write it against the old surface.
- **One file per finding class, one assertion per invariant:** state unchanged after a forged
  frame, file unchanged after a refused start, N items in → N items out.

## Gates that must stay green before a push

`cargo test --locked` (default and feature configs), `cargo clippy --locked --all-targets`
with `-D warnings`, `cargo audit` against the repo allowlist, the FFI smoke job and the
package job. All of them run in CI, so a push that skips clippy locally turns the matrix red
on the branch the owner is watching.
