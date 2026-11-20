#!/usr/bin/env python3
"""Ground-truth probe for a live SimpleX smp-server over TLS 1.3.

Usage: smp_tls_probe.py <host> <port> <keyHashB64url>

Does the SMP handshake (reads server hello, sends clientHello) then sends a
PING and prints whatever comes back (hex) or EOF. Use it to diff your own
encoder's bytes against the real server byte-for-byte. A PONG means interop
reached the command layer; EOF means the server rejected something — diff hex.
"""
import socket, ssl, sys, struct, base64

BLOCK = 16384

def pad(msg: bytes) -> bytes:
    return struct.pack(">H", len(msg)) + msg + b"#" * (BLOCK - 2 - len(msg))

def short(b: bytes) -> bytes:
    assert len(b) <= 255
    return bytes([len(b)]) + b

def large(b: bytes) -> bytes:
    return struct.pack(">H", len(b)) + b

def main():
    host, port, kh_b64 = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    kh = base64.urlsafe_b64decode(kh_b64 + "=" * (-len(kh_b64) % 4))
    assert len(kh) == 32, f"keyHash must be 32 bytes, got {len(kh)}"

    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    ctx.minimum_version = ssl.TLSVersion.TLSv1_3
    ctx.maximum_version = ssl.TLSVersion.TLSv1_3
    ctx.set_alpn_protocols(["smp/1"])
    raw = socket.create_connection((host, port), timeout=10)
    s = ctx.wrap_socket(raw, server_hostname=host)
    print("TLS ok, ALPN:", s.selected_alpn_protocol(), "version:", s.version())

    def read_block():
        buf = b""
        while len(buf) < BLOCK:
            chunk = s.recv(BLOCK - len(buf))
            if not chunk:
                raise EOFError(f"server closed; got {len(buf)} bytes")
            buf += chunk
        ln = struct.unpack(">H", buf[:2])[0]
        return buf[2:2 + ln]

    sh = read_block()
    minv, maxv = struct.unpack(">HH", sh[:4])
    sid_len = sh[4]
    sid = sh[5:5 + sid_len]
    print(f"SERVER HELLO ({len(sh)}B): {sh[:60].hex()}")
    print(f"  minVer={minv} maxVer={maxv} sessionId={sid.hex()}")

    # client hello v17: authPubKey=Nothing -> EMPTY (zero bytes, v>=7, NOT '0');
    # proxyServer Bool 'F' (v>=14); clientService Maybe '0' (v>=16)
    v = min(max(17, minv), maxv)
    ch = struct.pack(">H", v) + short(kh) + b"F" + b"0"
    s.sendall(pad(ch))
    print(f"CLIENT HELLO sent (v={v}): {ch.hex()}")

    # PING transmission (normal client, v>=7): authenticator short("") | corrId | entityId short("") | "PING".
    # serviceSig and sessId are NOT on the wire for a normal v>=7 client.
    corr = bytes(range(24))
    tr = short(b"") + short(corr) + short(b"") + b"PING"
    block = bytes([1]) + large(tr)
    s.sendall(pad(block))
    print(f"PING block sent, transmission: {tr.hex()}")

    s.settimeout(8)
    try:
        rb = read_block()
        print(f"RESPONSE ({len(rb)}B): {rb[:120].hex()} {rb[:120]!r}")
    except EOFError as e:
        print("EOF:", e)
    except socket.timeout:
        print("TIMEOUT: server open but no reply")
    s.close()

if __name__ == "__main__":
    main()
