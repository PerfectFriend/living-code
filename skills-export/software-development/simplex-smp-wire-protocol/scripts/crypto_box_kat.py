#!/usr/bin/env python3
"""Deterministic libsodium crypto_box KAT generator.

Settles cryptoBox semantics disputes without guessing: prints a fixed
(seeded) vector {sender_sk, recipient_pk, nonce, msg, expected tag||ct}
produced by libsodium crypto_box via PyNaCl, plus a ready-to-paste Rust
test asserting:  secretbox(key = HSalsa20(DH(sender_sk, recipient_pk), 0^16),
nonce, msg) == expected   (wire order tag(16) || ciphertext).

The raw-DH variant (secretbox without the HSalsa20 pre-layer) must NOT
match the same vector — assert that too, it pins the beforenm rule.

Usage:
    python3 scripts/crypto_box_kat.py
Requires: PyNaCl (pip install pynacl). Fully offline and deterministic:
same vector on every run, safe to embed verbatim in a regression test.
"""
import json
import sys

try:
    from nacl.public import Box, PrivateKey
except ImportError:
    sys.exit("PyNaCl is required: pip install pynacl")

# Fixed seeds => identical vector on every run.
SENDER_SK = bytes(range(1, 33))      # 0x01..0x20
RECIPIENT_SK = bytes(range(33, 65))  # 0x21..0x40
NONCE = bytes(range(101, 125))       # 24 bytes, 0x65..0x7c
MSG = b"crypto_box KAT: HSalsa20 pre-layer required, wire is tag||ct"

sender = PrivateKey(SENDER_SK)
recipient = PrivateKey(RECIPIENT_SK)
# libsodium crypto_box output = tag(16) || ciphertext (NaCl order)
wire = Box(sender, recipient.public_key).encrypt(MSG, NONCE).ciphertext

vector = {
    "sender_sk_hex": SENDER_SK.hex(),
    "recipient_pk_hex": recipient.public_key.encode().hex(),
    "nonce_hex": NONCE.hex(),
    "msg_hex": MSG.hex(),
    "expected_tag_ct_hex": wire.hex(),
}
print(json.dumps(vector, indent=2))


def arr(hexstr: str) -> str:
    return "[" + ", ".join(f"0x{b:02x}" for b in bytes.fromhex(hexstr)) + "]"


print("\n// Paste into a Rust test (x25519-dalek + crypto_secretbox + your hsalsa20):")
print("#[test]")
print("fn crypto_box_kat_libsodium() {")
print(f"    let sender_sk = {arr(SENDER_SK.hex())};")
print(f"    let recipient_pk = {arr(recipient.public_key.encode().hex())};")
print(f"    let nonce = {arr(NONCE.hex())};")
print(f"    let msg: &[u8] = &{arr(MSG.hex())};")
print(f"    let expected = {arr(wire.hex())};")
print("    let dh = x25519(sender_sk, recipient_pk);                     // X25519 shared secret")
print("    let key = hsalsa20(&dh, &[0u8; 16]);                           // beforenm pre-layer — REQUIRED")
print("    let ct = crypto_secretbox_encrypt(&key, &nonce.into(), msg);  // crate emits tag||ct natively")
print("    assert_eq!(ct.as_slice(), &expected[..]);")
print("    // and the raw-DH variant must fail:")
print("    // assert_ne!(crypto_secretbox_encrypt(&dh, &nonce.into(), msg).as_slice(), &expected[..]);")
print("}")
