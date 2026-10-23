# Dart/Flutter port of the honest-crypto v2 core

Porting the `feat/honest-crypto` key material to Dart. The protocol is unchanged —
same algorithms, same SPKI, same DER signatures — so peerIds, contact cards and
envelopes stay valid across Electron and Flutter nodes.

## Library choice — verify before building on it

- `package:cryptography`'s **pure-Dart** backend does not implement ECDSA or
  ECDH: `newKeyPair()` throws `UnimplementedError`. Reach for it only after
  confirming a native backend is actually linked; do not assume.
- `package:pointycastle` is a full Bouncy Castle port and works in pure Dart.
  It is the working choice for desktop/mobile crypto in a Flutter app.

## pointycastle 3.9.1 API landmines

Each of these cost a compile-fix cycle; the symptom is a type error at the call
site, and the fix is not the obvious one.

- **Imports are reorganised from older pointycastle.** ASN.1 primitives live in
  `asn1/primitives/`, `AESEngine` in `block/aes.dart`, `GCMBlockCipher` in
  `block/modes/gcm.dart`, HKDF in `key_derivators/hkdf.dart`, RNG in
  `random/fortuna_random.dart`. Grep the package dir instead of assuming the
  old `symmetric/` + `keys/` layout.
- **`encodedBytes` is null until you call `encode()`.** The field is only
  populated during encoding; reading it directly throws a null check error.
  Always `seq.encode()`.
- **ASN.1 constructors take named params** — `ASN1Sequence(elements: [...])`,
  `ASN1BitString(stringValues: ...)`, `ASN1OctetString(octets: ...)` — and
  parsing is `fromBytes`, not `fromAsn1Bytes`.
- **`ASN1ObjectIdentifier` takes decoded OID nodes, not encoding bytes.**
  `1.2.840.10045.2.1` is passed as `[1, 2, 840, 10045, 2, 1]`.
- **Its parser mis-decodes multi-byte OID nodes**: `0x86 0x48` (which is 840)
  becomes 72. The encoder is correct, so do not "fix" a correct SPKI to match
  the parser — validate incoming OIDs against **raw `valueBytes`**. Breaking
  your own standards-conformant output to satisfy a buggy peer parser would
  make foreign keys unreadable.
- **`BigInt.toUnsigned()` returns a `BigInt`, not bytes.** Serialise
  coordinates with your own fixed-width helper; a 31-byte coordinate where 32
  are expected yields a different key.
- **`newKeyPairFromSeed(seed)` is not a private key.** The seed is hashed, so
  the derived key differs from the input and signatures land under a different
  public key. Restore EC keys from stored `d`/`x`/`y` via `EcKeyPairData`.
- **The lazy registry needs an explicit RNG.** `ECKeyGenerator.init` and
  `ECDSASigner.init` internally call `SecureRandom()` with no name, which throws
  "No algorithm registered". Pass `ParametersWithRandom(..., FortunaRandom()..seed(...))`.
  `FortunaRandom` requires a **32-byte** seed — it rejects anything else.
- **Prefer deterministic ECDSA via RFC 6979** by passing an HMAC as the signer's
  second argument. `k` then becomes a function of key and message, removing the
  classic ECDSA key-recovery weakness via repeated `k` values, and removing the
  RNG dependency from signing entirely.

## GCM gotchas

- **`process()` already returns ciphertext including the 16-byte tag, and on
  decryption verifies it, throwing `InvalidCipherTextException` on tamper.
  Calling `doFinal()` afterwards checks the same tag a second time and
  **throws on a perfectly valid message**. Do not call it.
- **Use AAD for envelope metadata.** Without it a courier can rewrite
  `senderPeerId` freely: the content stays genuine but the claimed author lies.
  Passing the addresses and timestamps as additional authenticated data makes
  any such edit break the tag. `hops` must stay out of AAD — a courier is
  *supposed* to append to it.
- `AEADParameters(KeyParameter(key), 128, nonce, aad)`.

## Design decision worth keeping

Skip PKCS#8 for private keys held in an OS keychain. Nothing outside the app
reads them, so a hand-rolled ASN.1 wrapper buys no interoperability and adds a
place to get it wrong. Store the 32-byte scalar.

## When a test contradicts the code, believe the test

The address-mismatch check was written against `senderPeerId`; the forgery test
correctly proved that a rewritten sender went undetected. Verify **recipient**
is us, then bind sender identity through the DH key agreement and the GCM tag —
a forged sender cannot produce a matching secret, so it fails closed.
