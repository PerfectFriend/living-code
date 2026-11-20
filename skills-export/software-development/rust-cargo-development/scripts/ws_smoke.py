#!/usr/bin/env python3
"""Raw-socket WebSocket smoke probe for a local JSON-RPC WS API (no external deps).

Usage: python3 ws_smoke.py [host] [port]
Checks: ping -> pong; unauthenticated method -> auth error (fail-closed);
oversized text frame -> connection closed by the server's size limit.
Exit 0 = all checks passed.
"""
import socket, base64, os, json, struct, sys

HOST = sys.argv[1] if len(sys.argv) > 1 else "127.0.0.1"
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 4010
OVERSIZE = 2 * 1024 * 1024  # must exceed the server's max_message_size


def ws_connect():
    s = socket.create_connection((HOST, PORT), timeout=5)
    key = base64.b64encode(os.urandom(16)).decode()
    req = (f"GET / HTTP/1.1\r\nHost: {HOST}:{PORT}\r\nConnection: Upgrade\r\n"
           f"Upgrade: websocket\r\nSec-WebSocket-Version: 13\r\nSec-WebSocket-Key: {key}\r\n\r\n")
    s.sendall(req.encode())
    resp = b""
    while b"\r\n\r\n" not in resp:
        resp += s.recv(4096)
    assert b"101" in resp.split(b"\r\n")[0], resp[:200]
    return s


def send_text(s, text):
    payload = text.encode()
    mask = os.urandom(4)
    header = bytearray([0x81])
    n = len(payload)
    if n < 126:
        header.append(0x80 | n)
    elif n < 65536:
        header.append(0x80 | 126); header += struct.pack(">H", n)
    else:
        header.append(0x80 | 127); header += struct.pack(">Q", n)
    header += mask
    masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
    s.sendall(bytes(header) + masked)


def recv_msg(s):
    def read(n):
        buf = b""
        while len(buf) < n:
            chunk = s.recv(n - len(buf))
            if not chunk:
                raise ConnectionError("eof")
            buf += chunk
        return buf
    b1, b2 = read(2)
    opcode = b1 & 0x0F
    n = b2 & 0x7F
    if n == 126:
        n = struct.unpack(">H", read(2))[0]
    elif n == 127:
        n = struct.unpack(">Q", read(8))[0]
    return opcode, read(n)


def rpc(s, method, params=None, rid=1):
    msg = {"jsonrpc": "2.0", "id": rid, "method": method}
    if params is not None:
        msg["params"] = params
    send_text(s, json.dumps(msg))
    op, payload = recv_msg(s)
    return json.loads(payload)


def main():
    s = ws_connect()
    r = rpc(s, "ping", rid=1)
    print("ping ->", json.dumps(r))
    assert r.get("result", {}).get("pong") is True, r

    r = rpc(s, "status", rid=2)  # any non-ping method must require auth
    print("no-auth method ->", json.dumps(r))
    assert "error" in r, "fail-closed auth expected"

    try:
        send_text(s, json.dumps({"jsonrpc": "2.0", "id": 3, "method": "ping", "pad": "x" * OVERSIZE}))
        op, payload = recv_msg(s)
        print("oversize -> opcode", op, payload[:120])
        raise SystemExit("oversize frame was NOT rejected")
    except (ConnectionError, socket.timeout, BrokenPipeError) as e:
        print("oversize -> connection closed:", e)
    s.close()
    print("WS SMOKE OK")


if __name__ == "__main__":
    main()
