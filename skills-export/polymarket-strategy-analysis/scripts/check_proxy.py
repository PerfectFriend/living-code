#!/usr/bin/env python3
"""Network diagnosis: SOCKS5 exit IP + Gamma-connectivity check.

Run from command line to verify the ParanoidX chain exit and Gamma connectivity.
No dependencies beyond stdlib + requests + websocket-client (already installed).
"""
import json
import subprocess
import sys

import requests
import websocket


def check_socks5_ip():
    """Return the external IP seen through SOCKS5 proxy 127.0.0.1:10815."""
    try:
        r = requests.get(
            "https://api.ipify.org",
            proxies={"http": "socks5h://127.0.0.1:10815", "https": "socks5h://127.0.0.1:10815"},
            timeout=20,
        )
        return r.text.strip()
    except Exception as e:
        return f"ERROR: {e}"


def check_gamma_rest():
    """Return (http_status, first_120_chars) from Gamma markets endpoint."""
    try:
        r = requests.get(
            "https://gamma-api.polymarket.com/markets",
            params={"limit": 1, "active": "true", "closed": "false"},
            proxies={
                "http": "socks5h://127.0.0.1:10815",
                "https": "socks5h://127.0.0.1:10815",
            },
            timeout=30,
        )
        return r.status_code, r.text[:120]
    except Exception as e:
        return f"ERROR: {e}"


def check_gamma_ws():
    """Return the WS handshake status (not whether it stays connected)."""
    try:
        ws = websocket.WebSocket(sslopt={"cert_reqs": "required"})
        ws.connect(
            "wss://gamma-api.polymarket.com/markets",
            socket_timeout=20,
        )
        ws.close()
        return "CONNECTED"
    except Exception as e:
        return f"BLOCKED/ERR: {str(e)[:80]}"


def main():
    ip = check_socks5_ip()
    gamma_status, gamma_text = check_gamma_rest()
    ws_status = check_gamma_ws()

    print(f"SOCKS5 exit IP: {ip}")
    print(f"Gamma REST status: {gamma_status}")
    print(f"Gamma REST body (first 120 chars): {gamma_text}")
    print(f"Gamma WS status: {ws_status}")

    # Quick verdict
    nl_range = ip.startswith("144.31.")
    gamma_ok = gamma_status == 200
    ws_blocked = "BLOCKED" in ws_status

    print("\nVerdict:")
    if nl_range and gamma_ok and ws_blocked:
        print("  NL exit + Gamma REST OK + WS DPI-blocked (expected config)")
    elif nl_range and gamma_ok and not ws_blocked:
        print("  NL exit + Gamma REST OK + WS not blocked (unusual)")
    elif not nl_range:
        print("  NOT NL exit — your proxy chain does not exit through Netherlands")
    else:
        print("  Unexpected combination — check the outputs above")


if __name__ == "__main__":
    main()