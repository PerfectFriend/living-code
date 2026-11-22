# Cross-implementation KAT against the official C reference

For a KEM/cipher that must match an existing implementation (SUPERCOP, the Haskell reference,
any vendored C), a self-round-trip test proves nothing — it only proves the Rust code agrees
with itself. The meaningful check compares bytes produced by TWO implementations.

## Procedure

1. **Find the official reference already vendored in the repo** (e.g. `simplexmq/cbits/*.c`
   from supercop). Prefer the vendored copy over a fresh download: it is the version the rest of
   the project claims compatibility with. Pin it by sha256 in the fixture header and in the test
   module docs.

2. **Check parameter parity BEFORE writing the harness.** Compare the Rust crate's documented
   sizes (public key / secret key / ciphertext / shared secret / seed length) with the reference
   headers. If the secret-key LAYOUT differs (not just the length), a byte-exact KAT is
   impossible — then scope the test to the shared secret and say so in the test name. Getting
   this wrong costs a full day of "the vectors don't match" debugging that is really a
   parameterization difference.

3. **Build a C harness over the reference** with a deterministic entropy source (a SplitMix64
   stream seeded from a fixed constant) that prints vectors as hex. Two modes: `gen` (emit
   pk/sk/ct/ss) and `dec` (decapsulate a given sk+ct and print the shared secret) — the second
   mode is what makes the reverse direction possible.

4. **Make the Rust side deterministic too**: keypair from a fixed seed (`generate_key_from_seed`),
   encapsulation from a fixed seed (`encapsulate_deterministic`). Without seeded APIs on both
   sides the vectors cannot be compared byte-for-byte.

5. **Assert BOTH directions** in the test:
   - the Rust port decapsulates the REFERENCE ciphertext with the REFERENCE secret key → the
     shared secret must equal the reference's;
   - the REFERENCE decapsulates a RUST ciphertext → the shared secret the reference prints must
     equal the one Rust produced for that ciphertext.
   Checking one direction only lets a divergence in the other path pass.

6. **Assert the lengths against the project's own constants** (not the fixture's numbers), so a
   change of the on-wire sizes fails the test instead of silently passing.

7. **Commit the fixture and the regeneration pipeline** (harness source, regenerate script,
   assembler). A fixture nobody can regenerate is a liability: it silently rots.

8. **Run a negative control before believing the test**: flip one byte of a reference shared
   secret in a scratch copy of the fixture, confirm the test FAILS, restore, confirm it passes.
   A KAT that cannot fail is not evidence.

## Pitfalls

- **The reference's hash wrapper may need OpenSSL** (`sha512.c` in supercop is an OpenSSL
  wrapper) — link with `-lcrypto` and expect the OpenSSL headers to be required.
- **The harness's hex parser must not require a NUL terminator** if the input line carries extra
  fields; select the sk/ct fields by their expected hex LENGTH instead of by position, so the
  same parser accepts both the `sk ct` and the richer `keyseed encseed pk sk ct ss` layouts.
- **A harness that parses by field position breaks when the fixture grows a field** — the
  failure reads as "the vectors don't match" rather than "the parser picked the wrong column".
- **Keep the reference's random source deterministic AND identical between the two modes** —
  otherwise the `gen` and `dec` paths disagree about the key material.
- **Never report a KAT as green without the negative control in the transcript** — the owner
  requires proof that the check can fail.
