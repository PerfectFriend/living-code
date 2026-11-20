#!/usr/bin/env python3
"""Reusable WS JSON-RPC smoke template for the nexxusd local API (127.0.0.1:4010).

The API is fail-closed and single-shot: one `auth` + ONE method call per
connection. This template opens a fresh connection per call.

Usage:
    from ws_rpc_smoke import call, call_noauth
    r = call("node_status")            # -> {"result": {...}}
    r = call("node_gc")                # -> {"result": {"deleted": N}}
    assert call("node_chunk_ttl", {"hash": "zz", "ttl_secs": 1}).get("error")
    assert call_noauth("node_status")["error"]["code"] == -32001
"""
import socket, base64, os, json, struct

HOST, PORT = "127.0.0.1", 4010
TOKEN = open(os.path.expanduser("~/.nexxus/api.token")).read().strip()


def ws_connect():
    s = socket.create_connection((HOST, PORT), timeout=5)
    key = base64.b64encode(os.urandom(16)).decode()
    s.sendall((f"GET / HTTP/1.1\r\nHost: {HOST}:{PORT}\r\nConnection: Upgrade\r\n"
               f"Upgrade: websocket\r\nSec-WebSocket-Version: 13\r\n"
               f"Sec-WebSocket-Key: {key}\r\n\r\n").encode())
    resp = b""
    while b"\r\n\r\n" not in resp:
        resp += s.recv(4096)
    assert b"101" in resp.split(b"\r\n")[0], resp[:200]
    return s


def send_text(s, text):
    p = text.encode()
    mask = os.urandom(4)
    n = len(p)
    h = bytearray([0x81])
    if n < 126:
        h.append(0x80 | n)
    elif n < 65536:
        h.append(0x80 | 126)
        h += struct.pack(">H", n)
    else:
        h.append(0x80 | 127)
        h += struct.pack(">Q", n)
    h += mask
    s.sendall(bytes(h) + bytes(b ^ mask[i % 4] for i, b in enumerate(p)))


def recv_text(s):
    h = s.recv(2)
    ln = h[1] & 0x7F
    if ln == 126:
        ln = struct.unpack(">H", s.recv(2))[0]
    elif ln == 127:
        ln = struct.unpack(">Q", s.recv(8))[0]
    d = b""
    while len(d) < ln:
        d += s.recv(ln - len(d))
    return d.decode()


def call(method, params=None, token=TOKEN):
    """Fresh connection: auth, then exactly one RPC. Returns the parsed response."""
    s = ws_connect()
    send_text(s, json.dumps({"jsonrpc": "2.0", "method": "auth",
                             "params": {"token": token}, "id": 0}))
    auth_resp = json.loads(recv_text(s))
    assert "error" not in auth_resp, auth_resp
    send_text(s, json.dumps({"jsonrpc": "2.0", "method": method,
                             "params": params or {}, "id": 1}))
    return json.loads(recv_text(s))


def call_noauth(method, params=None):
    """Without auth: every non-ping method must be refused with -32001."""
    s = ws_connect()
    send_text(s, json.dumps({"jsonrpc": "2.0", "method": method,
                             "params": params or {}, "id": 1}))
    return json.loads(recv_text(s))


if __name__ == "__main__":
    r = call("node_status")
    assert "result" in r, r
    print("WS OK: node", r["result"]["node_id"][:12] + "…")
    r = call_noauth("node_status")
    assert r.get("error", {}).get("code") == -32001, r
    print("NO-AUTH DENIED OK (-32001)")
