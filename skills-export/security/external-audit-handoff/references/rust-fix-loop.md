# Rust fix-loop pitfalls (audit-fix rounds on a Rust workspace)

Rules distilled from repeated fix rounds. Each rule stands on its own.

## Widening a helper signature breaks its test call sites
- Before changing a function's signature, grep the same crate for every call site — **including the `#[cfg(test)]` module in the same file**: `grep -n '<fn_name>(' crates/<c>/src/*.rs`. Tests construct the old argument list literally and fail with arity/type errors that look like logic bugs.
- Prefer fixing call sites with a targeted regex over manual edits when the pattern is uniform (e.g. inserting a new `None` argument into every `auth_gate(...)` call), then let `cargo test` enumerate anything missed.

## Verify a new crate's API from the vendored source, not from memory or docs
- Before coding against a crate you have not used in this workspace: check which versions the local index actually resolves (the `cargo build` error lists candidates) and read the real API in the registry source: `ls ~/build/rust/cargo/registry/src/*/<crate>-<ver>/src/` then `grep -n 'pub fn' ...`. Doc examples lag the published version — e.g. `minisign-verify` 0.3 has `Signature::decode` (not `from_base64`) and `PublicKey::verify(msg, sig, quiet)` with 3 args, and `sha2` needs `use sha2::Digest` in scope for `Sha256::digest`.
- Feature-gated deps: add the feature to the crate that owns the code path, and make it a `default` feature only when the audit requires the path on by default.

## Pin GitHub Actions by commit SHA resolved live, never from memory
- Resolve with `git ls-remote https://github.com/<owner>/<repo> refs/tags/vN` (annotated tags need the `^{}` form: filter `refs/tags/vN^{}`), then write `uses: owner/action@<sha> # vN`. A SHA recalled from memory is unverifiable and may pin a tag that has moved or never existed. Renamed/moved actions (e.g. `android-actions/setup-android-sdk` → `android-actions/setup-android`) 404 — confirm the repo path first.

## Hedged parallel I/O over borrowed references: join_all, not tokio::spawn
- `tokio::spawn` requires `'static`; moving a borrowed `&net`/`&self` into it fails with E0521 (borrowed data escapes). Collect the futures borrowing the reference and await `futures_util::future::join_all(futs)` inline instead — same concurrency, no lifetime problem. Take the first `Ok` result (`into_iter().find_map(|r| r.ok())`), and avoid a `for … break` loop, which clippy flags as never-looping.

## Stream large files instead of loading them whole
- `std::fs::read` of a user file loads it fully into RAM and blocks a tokio worker. Read with `tokio::fs::File` + `AsyncReadExt` in fixed-size chunks; write the result with `tokio::fs::File::create` + `write_all` + `sync_all`. Chunk size is part of the on-disk manifest format — changing it breaks existing manifests, so treat it as a migration, not a tweak.
- **Evolving an on-disk/JSON format: keep a legacy reader branch, hash the new layout.** When a field grows past its old limit (e.g. a chunk list that must become segmented), do not break old artifacts: store the new parameters IN the artifact (`chunk_size`, `segments` with per-segment SHA256) and keep the writer's legacy inline layout readable by the same code path (`manifest["chunks"]` fallback when `segments` is absent). The old reader must still verify and serve old files; add a round-trip test that reads a legacy-shaped manifest and a segmented one.

## Match arms are patterns, not statement lists
- `match x { Some(v) => let y = f(v), ... }` is a syntax error ("expected pattern, found `let`") — an arm body is an expression, and `let` is a statement. Wrap the arm body in a block (`=> { let y = f(v); ... }`) or move the statements after the match. The error points at the `let` inside the arm, far from the real cause.

## "No method found for enum Result<T,E>" means a missing unwrap, not a missing API
- When the compiler says `no method named 'prologue'/'clone'/... found for enum Result<T, E>`, the receiver is an un-unwrapped `Result` — the builder chain needs `.unwrap()`/`?` before the method, or the method is being called on the wrong value. Fix the chain first; only then conclude the type lacks the method.

## clippy -D warnings turns style lints into gate failures
- Under `-D warnings`, `assert_eq!(x, true)` fails the build as `bool_assert_comparison` — write `assert!(x)`. Same class: never-looping `for … break` (use `find_map`/`position`), and unused imports a change orphaned. Run clippy with CI's exact flags before committing, not after.

## E0499 double mutable borrow in a hand-written AsyncRead/AsyncWrite impl
- `match &mut self.rstate { ... }` in a block that also polls `Pin::new(&mut self.inner)` borrows `self` mutably twice. Extract one field into a local (`let st = &mut self.rstate;`) before the match, or split the state machine so each borrow scope touches one field.

## Retire duplicate implementations by moving them to archive/, and unhook their CI
- For a "two daemons / two UIs" finding: `git mv` the legacy tree into `archive/<name>/`, add `archive/README.md` stating what lives there and that it is not built or deployed, and remove CI steps that still build the root copy (root `npm ci`/`npm run lint`/`npm test` after a Vite UI moves out; give remaining npm steps an explicit `working-directory:`). Deleting instead of archiving loses the reference the next audit round diffs against.

## Same-port protocol upgrade: sniff a magic prefix, never content
- To run wire v4 alongside v3 on ONE port, prefix the new handshake with a 4-byte magic (e.g. `b"NXV4"`) on both dial and responder. Do NOT sniff content: a Noise XX msg1 starts with a random ephemeral pubkey, so byte-pattern sniffing on `"Nois"` never matches — the protocol name only feeds the hash init, it is not on the wire.
- The magic read as u32 BE must be unambiguous against the old framing: `0x4E585634` (~1.3 GB) exceeds any sane `MAX_FRAME_LEN` (4 MiB), so a v3 length prefix can never collide with it.
- Give the sniff an env kill-switch (`NEXXUS_P2P_V4_SNIFF=0` = pure old protocol) and keep the separate new-version port available behind its own env (`=0` disables).

## A peek() in the accept path is part of the handshake timeout budget
- `TcpStream::peek` pends until bytes arrive; a client that sends nothing would hang forever if the peek has no timeout. Wrap it in the SAME `HANDSHAKE_TIMEOUT` the first real frame gets.
- On peek timeout, DROP the connection immediately (release the per-IP slot, bump the handshake-timeout metric, return) — do not fall through to the old handler, whose own first-frame timeout would double the effective deadline and break the handshake-timeout regression test.
