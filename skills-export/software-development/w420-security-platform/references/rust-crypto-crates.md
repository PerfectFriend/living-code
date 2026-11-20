# Rust crypto crates — API shapes that compile on first try (W420 workspace)

Distilled compile-time gotchas from the wallet (BIP-39/BIP-32/secp256k1/EIP-155) and PQC (ML-KEM-768) modules. Check here BEFORE writing crypto code; verify against the version pinned in `Cargo.lock`.

## bip39 — the crate name ≠ the add() name
- Adding `bip39 = "2"` gives `use bip39::{Language, Mnemonic, MnemonicType, Seed}` — there is no `tiny_bip39` module. Importing `tiny_bip39::…` fails even though the manifest line says `bip39`.
- Generate with `Mnemonic::new(MnemonicType::Words24, Language::English)`; seed via `Seed::new(&mnemonic, "")` → `as_bytes()` for the 64-byte BIP-39 seed input to BIP-32.

## k256 0.13 + ff 0.13 — raw scalar arithmetic
- `use k256::elliptic_curve::PrimeField;` is REQUIRED wherever you call `FieldBytes` / `Scalar::from_repr` — without the trait in scope the methods don't exist (E0599), even though the types are in scope.
- `Scalar::from_repr(FieldBytes)` returns a `CtOption`, not a plain `Option` — wrap with `Option::from(...)` and annotate the target type (`Option::<k256::Scalar>::from(...)`) for inference.
- Child-key derivation is scalar math: `to_nonzero_scalar()` on the secret plus the IL offset — go through `NonZeroScalar`/`Scalar`, not `SecretKey` arithmetic.
- Re-derive the verification key from a secret with `SigningKey::from(key).verifying_key()`; the public curve point → uncompressed SEC1 bytes for address hashing.

## rlp 0.6 — bytes vs lists
- `RlpStream::append(&b)` (a `&[u8]`) is appended as a single byte-string; to append an item implementing `Encodable` pass `&item`. Passing a `Vec<u8>` or `[u8; N]` where a slice is expected is the usual first failure.
- For legacy/typed tx payloads, unit-test with a KNOWN VECTOR (e.g. ethers `serializeTransaction`) — a wrong field count still RLP-encodes fine and looks right.

## Rust format! — the default padding char is SPACE
- `{:<018}` / `{:>018}` pad with SPACES, not zeros — a decimal-fraction→integer conversion like `format!("{frac:<018}")` silently corrupts wei values. Use explicit zero-fill: `format!("{frac:0<18}")`.

## ml-kem 0.2.x (RustCrypto, FIPS 203) — trait dance
- Keygen: `use ml_kem::{KemCore, MlKem768}` — `MlKem768::generate(&mut rng)` needs `KemCore` in scope and returns `(DecapsulationKey, EncapsulationKey)`.
- KEM ops: `use ml_kem::kem::{Encapsulate, Decapsulate}` (re-exported submodule) — `ek.encapsulate(&mut rng)` / `dk.decapsulate(&ct)` return `Result`.
- Key types are generic over PARAMETER SETS, not the type aliases: `EncapsulationKey<MlKem768Params>`, `DecapsulationKey<MlKem768Params>` (from `ml_kem::kem`). The `MlKem512/768/1024` aliases are only for KEM calls.
- Bytes ↔ keys: `from_bytes(&array)` / `as_bytes()` (needs `EncodedSizeUser` in scope), where the array type is `Encoded<T>` = `Array<u8, <T as EncodedSizeUser>::EncodedSize>`; build it from a slice with `ml_kem::array::Array::try_from(bytes)` — it enforces the exact length (ek 1184, dk 2400, ct 1088 for ML-KEM-768) and errors on a wrong-size hex string.
- The KEM ciphertext type for decapsulation is `ml_kem::Ciphertext<MlKem768>` (Array over `KemCore::CiphertextSize`) — decode hex with `Array::try_from` directly; do NOT reuse a key-typed helper for it.

## Keyring pattern (secrets at rest, keys never leave Rust)
- Per-domain encrypted keyring under `~/.w420/<domain>/` with `0600`: JSON `{address, label, salt, nonce, ciphertext}`; KDF PBKDF2-HMAC-SHA256 ≥600k → AES-256-GCM key; expose ONLY addresses/signatures to the frontend; reveal commands are gated by the user password.
- Unit-test in this order: KNOWN VECTOR first (phrase → expected address/privkey from a documented vector), then seal↔open roundtrip, then negative paths (wrong password, tampered ciphertext → AES-GCM tag failure).
