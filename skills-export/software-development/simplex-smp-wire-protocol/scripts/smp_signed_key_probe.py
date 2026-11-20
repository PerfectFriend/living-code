#!/usr/bin/env python3
"""Probe an SMP server handshake: cert chain, identity fingerprint, signed session key.

Usage:
    python3 smp_signed_key_probe.py <host> <port>

Prints:
  * negotiated version range + session id length
  * every certificate of the chain with its SHA-256 fingerprint (base64url, no padding).
    The fingerprint that equals the server's printed "Fingerprint:" is the keyHash to pin -
    normally the LAST cert of the chain (the identity/CA cert), not the leaf.
  * the DER structure of the Signed session-key object
  * which signed-byte form verifies the Ed25519 signature:
        bare SPKI (44B)   vs   SEQUENCE-wrapped SPKI (46B)
    (the crypton-x509 rule: the signed bytes carry one extra Start Sequence)
  * the extracted X25519 session public key

Requires only the stdlib; the signature check is done with `cryptography` when installed.
Without it the script prints the exact openssl command to verify by hand:
    openssl pkeyutl -verify -pubin -inkey leaf_pub.pem -rawin -in <msg> -sigfile sig.bin
"""

import argparse
import base64
import hashlib
import socket
import ssl
import struct
import sys


def recv_block(sock):
    """Read one transport block: u16 length + payload."""
    hdr = b""
    while len(hdr) < 2:
        chunk = sock.recv(2 - len(hdr))
        if not chunk:
            raise RuntimeError("connection closed while reading the block header")
        hdr += chunk
    n = struct.unpack(">H", hdr)[0]
    buf = b""
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise RuntimeError("connection closed while reading the block body")
        buf += chunk
    return buf


def tlv(buf, off):
    """Parse one DER TLV -> (tag, content, next_offset)."""
    tag = buf[off]
    first = buf[off + 1]
    if first & 0x80 == 0:
        length, header = first, 2
    else:
        count = first & 0x7F
        length = int.from_bytes(buf[off + 2:off + 2 + count], "big")
        header = 2 + count
    return tag, buf[off + header:off + header + length], off + header + length


def der_wrap_sequence(inner):
    """Wrap DER content in a SEQUENCE (crypton-x509's extra Start Sequence)."""
    out = bytearray([0x30])
    n = len(inner)
    if n < 128:
        out.append(n)
    else:
        size = n.to_bytes((n.bit_length() + 7) // 8, "big")
        out.append(0x80 | len(size))
        out += size
    out += inner
    return bytes(out)


def b64u(raw):
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def parse_hello(payload):
    pos = 0
    min_v, max_v = struct.unpack(">HH", payload[pos:pos + 4])
    pos += 4
    sid_len = payload[pos]
    pos += 1
    session_id = payload[pos:pos + sid_len]
    pos += sid_len
    count = payload[pos]
    pos += 1
    certs = []
    for _ in range(count):
        ln = struct.unpack(">H", payload[pos:pos + 2])[0]
        pos += 2
        certs.append(payload[pos:pos + ln])
        pos += ln
    signed_len = struct.unpack(">H", payload[pos:pos + 2])[0]
    pos += 2
    signed = payload[pos:pos + signed_len]
    return min_v, max_v, session_id, certs, signed


def describe_signed(signed):
    """Split the Signed DER into (spki, signature) and report the layout."""
    _, outer, _ = tlv(signed, 0)
    tag, first, nxt = tlv(outer, 0)
    if tag == 0x04:            # OCTET STRING variant: the SPKI is inside it
        _, spki, nxt = tlv(first, 0)
    else:                      # SEQUENCE variant: the SPKI is the element itself
        spki = first
    tag2, alg, nxt2 = tlv(outer, nxt)
    tag3, sig_bits, _ = tlv(outer, nxt2)
    signature = sig_bits[1:] if tag3 == 0x03 and len(sig_bits) > 1 else b""
    layout = [
        f"element1 tag=0x{tag:02x} len={len(first)}",
        f"element2 tag=0x{tag2:02x} len={len(alg)} (algorithm id)",
        f"element3 tag=0x{tag3:02x} len={len(sig_bits)} (signature)",
    ]
    return spki, signature, layout


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("host")
    ap.add_argument("port", type=int)
    args = ap.parse_args()

    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    ctx.set_alpn_protocols(["smp/1"])
    with socket.create_connection((args.host, args.port), timeout=20) as sock:
        with ctx.wrap_socket(sock, server_hostname=args.host) as tls:
            tls.settimeout(20)
            payload = recv_block(tls)

    min_v, max_v, session_id, certs, signed = parse_hello(payload)
    print(f"version range: {min_v}..{max_v}")
    print(f"session id: {len(session_id)} bytes")
    print(f"cert chain: {len(certs)} cert(s)")
    for i, der in enumerate(certs):
        fp = hashlib.sha256(der).digest()
        print(f"  cert[{i}] sha256={b64u(fp)} ({fp.hex()})")

    spki, signature, layout = describe_signed(signed)
    print("Signed object:")
    for line in layout:
        print("  " + line)
    print(f"  SPKI ({len(spki)}B): {spki.hex()}")
    print(f"  signature ({len(signature)}B): {signature.hex()}")

    session_pub = spki[-32:]
    print(f"server session X25519 public key: {session_pub.hex()}")

    candidates = [
        ("bare SPKI", spki),
        ("SEQUENCE-wrapped SPKI", der_wrap_sequence(spki)),
    ]
    try:
        from cryptography import x509
        from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
    except ImportError:
        print("\ncryptography not installed - verify by hand:")
        with open("/tmp/leaf_pub.pem", "wb") as fh:
            fh.write(b"")
        print("  openssl x509 -inform DER -in leaf.crt -pubkey -noout > leaf_pub.pem")
        for name, msg in candidates:
            with open("/tmp/msg.bin", "wb") as fh:
                fh.write(msg)
            print(f"  # {name}: openssl pkeyutl -verify -pubin -inkey leaf_pub.pem -rawin "
                  f"-in /tmp/msg.bin -sigfile sig.bin")
        return 0

    leaf = x509.load_der_x509_certificate(certs[0])
    pub = leaf.public_key()
    print("\nsignature check against the leaf certificate key:")
    verified = None
    for name, msg in candidates:
        try:
            pub.verify(signature, msg)
            print(f"  VERIFIED over {name} ({len(msg)}B)")
            verified = name
        except Exception:
            print(f"  not verified over {name} ({len(msg)}B)")
    if verified is None:
        print("  no candidate form verified - dump the raw bytes and compare with the "
              "reference implementation (crypton-x509 objectToSignedExact)")
        return 1
    print(f"\nsigned-byte form in use: {verified}")
    print(f"keyHash to pin (compare with the server's printed Fingerprint): see the cert list above")
    return 0


if __name__ == "__main__":
    sys.exit(main())
