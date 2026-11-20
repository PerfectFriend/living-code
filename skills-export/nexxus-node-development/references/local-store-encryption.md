# Local store encryption at rest (nexxusd store.redb)

## Design contract

- **Key**: `StoreKey::derive(seed)` in `crates/nexxus-node/src/at_rest.rs` — HKDF-SHA256 (RFC 5869, extract+expand implemented on `hmac`+`sha2` from workspace deps, no extra crate) over the 64-byte BIP-39 seed. salt = `nexxus-store-v1`, info = `nexxus-store-key`. Seed reaches the node via `NodeIdentity.seed` (`identity_store.rs`).
- **Cipher**: XChaCha20-Poly1305 (`chacha20poly1305` workspace crate). Nonce = first 24 bytes of the chunk's `ChunkHash`. Safety argument: `ChunkHash = SHA-256(payload)`, so key+nonce repeats only for identical plaintext — the hash already reveals equality publicly. redb stores only `ciphertext || tag(16)`; the nonce is never stored.
- **Format flag**: meta key `store_encryption` = `xchacha20poly1305-v1`. Absent = legacy plaintext store (migrated on first `enable_encryption`); present+unknown = hard error.
- **File perms**: `ChunkStore::open` sets the store file to 0600 on unix.

## Migration semantics (`ChunkStore::enable_encryption`)

1. Flag present + matches v1 → validate key by decrypting the first listed chunk; wrong key → `Err`, daemon exits 1 (fail-closed). Returns 0 migrated.
2. Flag absent → read all (hash, plaintext) pairs in one read tx, encrypt each and insert in ONE write tx together with the flag; progress to stderr every 1000 chunks. Returns number migrated.
3. `put_chunk`/`get_chunk` transparently encrypt/decrypt when the key is set; `list_chunk_hashes` stays plaintext (keys are public hashes).

## Testing

- Unit (`at_rest`): encrypt/decrypt roundtrip, wrong key fails, tampered tag fails, distinct hashes → distinct ciphertexts, HKDF deterministic + seed-sensitive.
- Unit (`storage`): encrypted roundtrip with raw-file scan proving plaintext is absent from `store.redb` bytes; migration test (plaintext store → enable → raw file clean → reopen validates key, 0 migrated); wrong key rejected on reopen; store file mode == 0600.
- Live smoke: scratch store + env overrides (see SKILL.md pitfalls), `nexxusd upload <file>` → `grep` the raw store for the payload (must be absent) → restart daemon → log says "already encrypted" → `nexxusd download <root> <out>` returns the original bytes.

## Known boundary (by design)

`meta.identity_mnemonic` is still plaintext inside the 0600 store file — full secret protection lands with the vault/PIN onboarding phase (vendored `nexxus-core::keys::vault`, duress-PIN). Do not "fix" it by encrypting the mnemonic with a key derived from itself; that adds complexity without security.
