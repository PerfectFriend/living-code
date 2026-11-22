# Cross-implementation KAT for a KEM (recipe: SUPERCOP sntrup761)

Applies to the Rust port of the SimpleX stack whose KEM is the `sntrup761`
crate, and to any future port that must prove wire compatibility with the
reference C code.

## Always-on rules

- **A KAT for a KEM is only real if it runs the OTHER implementation.** A Rust port that only round-trips against itself proves nothing about wire compatibility. Drive the reference C code (it takes an injectable entropy callback) and compare bytes.
- **Compare the secret-key byte layout of both implementations BEFORE writing the vectors.** If the layouts differ, a byte-exact KAT is impossible and only self-consistency is available — establish this first, not after the vectors exist.
- **Assert BOTH directions**: the Rust port decapsulates the reference ciphertext with the reference secret key, AND the reference decapsulates a Rust-produced ciphertext. One direction leaves half the implementation unverified.
- **Every KAT needs a negative control**: corrupt one byte of a fixture value and confirm the test FAILS, then restore it. A KAT that cannot fail is not evidence.
- **Record the reference source and its sha256 in the fixture header, and keep the generator in the repo**, so a third party can rebuild and audit the vectors.

## The reference

- Source: `simplexmq/cbits/sntrup761.c` (+ `sntrup761.h`, `sha512.c`), vendored
  with the Haskell reference implementation; it is the supercop-20201130
  sntrup761 (public domain: D. J. Bernstein, Ch. Chuengsatiansup, T. Lange,
  C. van Vredendaal).
- sha256 of `sntrup761.c`:
  `54f135627eb965bc41f3296e206b593694186060e08256c2a039bf1966e3e017` — put
  this in the fixture header and in the test comment.
- API — the entropy source is injectable, which is what makes a deterministic
  KAT possible at all:
  `sntrup761_keypair(pk, sk, ctx, random)`,
  `sntrup761_enc(c, k, pk, ctx, random)`,
  `sntrup761_dec(k, c, sk)`.
- Build: `gcc -O2 -o kat kat_harness.c sntrup761.c sha512.c -lcrypto` — the
  vendored `sha512.c` is an OpenSSL wrapper, so libssl is required.
- Sizes: pk 1158 B, sk 1763 B, ct 1039 B, ss 32 B. The secret-key layout is
  `f | ginv | pk | rho | cache` — IDENTICAL in the reference and in the Rust
  port, and that identity is what makes a byte-exact comparison possible.
  Verify the layout in both implementations before comparing anything: a
  mismatch turns the whole idea into self-consistency only.

## Harness

`scripts/supercop_sntrup761_kat.c`: drives the reference with a deterministic
SplitMix64 byte stream and prints hex vectors.

    ./kat gen <seed> <count>   -> "V <i>" blocks: PK / SK / CT / SS
    ./kat dec <file>           -> decapsulates "<sk> <ct>" lines, prints SS

The reference's own `dec` must reproduce its own `enc` secret — assert that
inside the harness, so a broken build cannot produce plausible-looking
vectors that "match" a broken port.

## Fixture format

`tests/fixtures/sntrup761_kat.txt`, one record per line:

    C <pk> <sk> <ct> <ss>                    reference-produced
    R <keyseed> <encseed> <pk> <sk> <ct> <ss_rust> <ss_ref>

`C` records come from the reference. `R` records come from the Rust port
(keypair from `generate_key_from_seed`, ciphertext from
`encapsulate_deterministic`) and carry BOTH the Rust shared secret and the
secret the REFERENCE computed for that same ciphertext (`ss_ref`) — that pair
is the encapsulation cross-check.

## Pipeline

1. `scripts/supercop_kat_regen.sh` builds the harness in a temp dir, runs
   `kat gen`, runs the ignored Rust-side generator test, runs `kat dec` over
   the Rust-side lines, and calls `scripts/supercop_kat_assemble.py` to write
   the fixture.
2. The Rust-side generator lives in the KAT test file as `#[test] #[ignore]`
   and writes `tests/fixtures/sntrup761_rust_side.txt`
   (`keyseed encseed pk sk ct ss_rust` per line). It must create the
   directory itself — `std::fs::write` does not create parents.
3. The harness's `dec` mode picks the sk/ct fields BY LENGTH (the line also
   carries seeds and the public key), so it survives the extra fields.

## The test

`tests/pqdr_supercop.rs`:
- loads the fixture and asserts the record lengths against the project's
  `KEM_PK_LEN` / `KEM_SK_LEN` / `KEM_CT_LEN` constants;
- for every `C` record: the Rust port decapsulates the reference ciphertext
  with the reference secret key and the shared secret must be identical (also
  through the project's own `kem_decaps` wrapper, not only the raw crate);
- for every `R` record: regenerating from the recorded seeds must reproduce
  pk/sk/ct/ss byte-for-byte, and `ss_rust` must equal `ss_ref`;
- **negative control**: flip one byte of a fixture secret and confirm the
  test fails; restore it and confirm it passes again.

## Pitfalls

- The `sntrup761` crate API is feature-gated: `generate_key_from_seed` needs
  `kgen`, `encapsulate_deterministic` needs `ecap`. `TryFrom<&[u8]>` builds a
  key from raw bytes and `AsRef<[u8]>` reads it back — that pair is how the
  reference material enters the Rust port.
- The reference calls its `random()` callback with 4-byte chunks
  (`urandom32`); a byte-wise PRNG is fine — determinism is what matters, not
  matching libc `rand()`.
- Do NOT try to match the reference's randomness consumption with the Rust
  port's (ChaCha20-seeded): the two sample their enc input differently, so
  identical seeds do NOT give identical ciphertexts. Compare shared secrets
  and decapsulated outputs instead; ciphertext bytes only have to match on
  the Rust side, where they are deterministic from its own seed.
- A KAT fixture legitimately contains test secret keys. That is test data,
  not a credential — but keep such fixtures under `tests/fixtures/` and never
  copy their values into reports or summaries.
