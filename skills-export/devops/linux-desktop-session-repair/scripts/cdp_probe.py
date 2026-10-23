#!/usr/bin/env python3
"""Prove a CDP-capable Chromium is usable by agents.

Checks the whole cycle: debug port answers, a target can be created, the page
finishes loading, text can be read back, and the target closes.

    uv venv cdp-venv --quiet
    uv pip install --python cdp-venv/bin/python websocket-client --quiet
    ./cdp-venv/bin/python cdp_probe.py [url]

Exit 0 = fully usable. Exit 1 = port or protocol problem.
"""
import json
import sys
import time
import urllib.request

import websocket  # websocket-client

BASE = "http://127.0.0.1:9222"
URL = sys.argv[1] if len(sys.argv) > 1 else "https://example.com"


def send(ws_url, method, params=None, _id=[0]):
    """Issue one CDP command and return its result."""
    _id[0] += 1
    ws = websocket.create_connection(ws_url, timeout=20)
    try:
        ws.send(json.dumps({"id": _id[0], "method": method,
                            "params": params or {}}))
        while True:
            msg = json.loads(ws.recv())
            if msg.get("id") == _id[0]:
                return msg.get("result", {})
    finally:
        ws.close()


def evaluate(ws_url, expression, _id=[1000]):
    """Runtime.evaluate returning the value directly (not the full envelope)."""
    _id[0] += 1
    ws = websocket.create_connection(ws_url, timeout=20)
    try:
        ws.send(json.dumps({"id": _id[0], "method": "Runtime.evaluate",
                            "params": {"expression": expression,
                                       "returnByValue": True}}))
        while True:
            msg = json.loads(ws.recv())
            if msg.get("id") == _id[0]:
                return msg.get("result", {}).get("result", {}).get("value")
    finally:
        ws.close()


def main():
    try:
        ver = json.load(urllib.request.urlopen(f"{BASE}/json/version", timeout=10))
    except Exception as exc:
        print(f"  ✗ порт 9222 не отвечает: {exc}")
        return 1
    print(f"  браузер: {ver['Browser']}  (протокол {ver['Protocol-Version']})")

    tid = send(ver["webSocketDebuggerUrl"], "Target.createTarget",
               {"url": URL})["targetId"]
    print(f"  вкладка создана: {tid[:12]}…")

    try:
        # Poll readyState: createTarget returns before the document loads, and
        # reading too early looks like a broken CDP endpoint.
        deadline = time.time() + 25
        ws = None
        while time.time() < deadline:
            pages = json.load(urllib.request.urlopen(f"{BASE}/json", timeout=10))
            page = next((p for p in pages if p.get("id") == tid), None)
            if page:
                ws = page["webSocketDebuggerUrl"]
                state = evaluate(ws, "document.readyState")
                if state == "complete":
                    break
            time.sleep(1)
        else:
            print("  ✗ страница не загрузилась за 25 с")
            return 1

        text = evaluate(ws, "(document.title||'') + ' :: ' + "
                          "(document.body ? document.body.innerText.slice(0,80)"
                          ".replace(/\\s+/g,' ') : '')")
        print(f"  страница: {text}")
        if not text or text.startswith(" :: ") or "chrome-error://" in (text or ""):
            print("  ✗ документ пуст или не загрузился")
            return 1
    finally:
        send(ver["webSocketDebuggerUrl"], "Target.closeTarget", {"targetId": tid})

    print("  ✓ CDP полностью работоспособен")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
