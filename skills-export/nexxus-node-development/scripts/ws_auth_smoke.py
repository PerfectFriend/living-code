#!/usr/bin/env python3
"""WS auth smoke probe for the nexxusd local API — Python stdlib only.

No `websockets`/`websocket-client` dependency: a minimal RFC6455 client
(handshake + masked text frames) is enough for JSON-RPC over ws://.

Scenarios (all must pass, exit 0):
  1. node_status WITHOUT auth  -> error.code == -32001, then WS Close frame
  2. ping without auth         -> result.pong == true, connection stays open
  3. auth with WRONG token     -> error.code == -32001, then WS Close frame
  4. auth with correct token   -> result.authenticated, then node_status
     on the SAME connection -> result with node_id

Env:
  NEXXUS_API_ADDR        host:port of the API   (default 127.0.0.1:4010)
  NEXXUS_API_TOKEN_FILE  token file to read      (default ~/.nexxus/api.token)

Usage against an isolated smoke daemon:
  SCRATCH=$(mktemp -d)
  NEXXUS_TOR=0 NEXXUS_LISTEN=127.0.0.1:4101 NEXXUS_API_ADDR=127.0.0.1:4010 \
    NEXXUS_API_TOKEN_FILE=$SCRATCH/api.token \
    nexxusd serve $SCRATCH/store.redb &   # terminal(background=true), record PID
  NEXXUS_API_TOKEN_FILE=$SCRATCH/api.token python3 scripts/ws_auth_smoke.py
  kill <daemon-pid>
"""

import base64
import json
import os
import socket
import struct
import sys

ADDR = os.environ.get("NEXXUS_API_ADDR", "127.0.0.1:4010")
HOST, PORT = ADDR.rsplit(":", 1)
PORT = int(PORT)
TOKEN_FILE = os.environ.get(
    "NEXXUS_API_TOKEN_FILE", os.path.expanduser("~/.nexxus/api.token")
)


def ws_connect():
    s = socket.create_connection((HOST, PORT), timeout=5)
    key = base64.b64encode(os.urandom(16)).decode()
    req = (
        f"GET / HTTP/1.1\r\nHost: {HOST}:{PORT}\r\nUpgrade: websocket\r\n"
        f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\n"
        f"Sec-WebSocket-Version: 13\r\n\r\n"
    )
    s.sendall(req.encode())
    resp = b""
    while b"\r\n\r\n" not in resp:
        chunk = s.recv(4096)
        if not chunk:
            raise ConnectionError("handshake: connection closed")
        resp += chunk
    assert b"101" in resp.split(b"\r\n")[0], resp[:120]
    return s


def ws_send(s, payload):
    data = payload.encode()
    h = bytearray([0x81])
    n = len(data)
    if n < 126:
        h.append(0x80 | n)
    elif n < 65536:
        h.append(0x80 | 126)
        h += struct.pack(">H", n)
    else:
        h.append(0x80 | 127)
        h += struct.pack(">Q", n)
    mask = os.urandom(4)
    h += mask
    s.sendall(bytes(h) + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))


def ws_recv(s):
    """Returns (opcode, payload). opcode 8 = Close frame."""
    def read(n):
        buf = b""
        while len(buf) < n:
            c = s.recv(n - len(buf))
            if not c:
                raise ConnectionError("closed")
            buf += c
        return buf

    b1, b2 = read(2)
    op = b1 & 0x0F
    n = b2 & 0x7F
    if n == 126:
        n = struct.unpack(">H", read(2))[0]
    elif n == 127:
        n = struct.unpack(">Q", read(8))[0]
    if b2 & 0x80:
        read(4)  # mask (server frames are unmasked, but be tolerant)
    return op, read(n)


def rpc(method, params=None, id=1):
    return json.dumps({"jsonrpc": "2.0", "id": id, "method": method,
                       "params": params or {}})


def recv_json(s):
    op, data = ws_recv(s)
    assert op == 1, f"expected text frame, got op={op}"
    return json.loads(data.decode())


def closed_after(s):
    """True if the next frame is a WS Close (op 8) or the TCP is gone."""
    try:
        op, _ = ws_recv(s)
        return op == 8
    except (ConnectionError, OSError):
        return True


def main():
    token = open(TOKEN_FILE).read().strip()
    ok = True

    s = ws_connect()
    ws_send(s, rpc("node_status"))
    r = recv_json(s)
    assert r.get("error", {}).get("code") == -32001, r
    c = closed_after(s)
    print(f"1. node_status without auth -> -32001, closed={c}")
    ok &= c

    s = ws_connect()
    ws_send(s, rpc("ping"))
    r = recv_json(s)
    assert r.get("result", {}).get("pong") is True, r
    ws_send(s, rpc("ping", id=2))  # same connection still usable
    r = recv_json(s)
    assert r.get("result", {}).get("pong") is True, r
    print("2. ping without auth -> pong, connection stays open: True")

    s = ws_connect()
    ws_send(s, rpc("auth", {"token": "0" * 64}))
    r = recv_json(s)
    assert r.get("error", {}).get("code") == -32001, r
    c = closed_after(s)
    print(f"3. auth with wrong token -> -32001, closed={c}")
    ok &= c

    s = ws_connect()
    ws_send(s, rpc("auth", {"token": token}))
    r = recv_json(s)
    assert r.get("result", {}).get("authenticated") is True, r
    ws_send(s, rpc("node_status", id=2))
    r = recv_json(s)
    res = r.get("result", {})
    assert "node_id" in res, r
    nid = res["node_id"]
    print(f"4. correct auth -> authenticated, node_status on same connection: node_id={nid[:16]}...")

    print("SMOKE", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
