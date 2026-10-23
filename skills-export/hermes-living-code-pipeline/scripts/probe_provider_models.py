#!/usr/bin/env python3
"""Probe liveness/latency of free models at an OpenAI-compatible provider.

Usage: probe_provider_models.py MODEL [MODEL...] [--base URL] [--rounds N] [--max-tokens N]
Key: $PROVIDER_API_KEY, else NVIDIA_API_KEY from ~/.hermes/.env.
Per model prints per-round: seconds, content chars (or ERR).
HTTP 200 with EMPTY content = answer hidden in reasoning tokens -> probe with
max_tokens >= 1024 and count content, not status.
"""
import json
import os
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

PROMPT = "Перечисли через запятую три цвета. Только список."


def load_key():
    for var in ("PROVIDER_API_KEY", "NVIDIA_API_KEY"):
        if os.environ.get(var):
            return os.environ[var]
    env_path = os.path.expanduser("~/.hermes/.env")
    if os.path.isfile(env_path):
        with open(env_path) as f:
            for line in f:
                for var in ("NVIDIA_API_KEY", "PROVIDER_API_KEY"):
                    if line.startswith(var + "="):
                        return line.split("=", 1)[1].strip()
    sys.exit("no API key: export PROVIDER_API_KEY")


def probe_once(model, base, key, max_tokens):
    t0 = time.time()
    try:
        req = urllib.request.Request(
            base.rstrip("/") + "/chat/completions",
            data=json.dumps({
                "model": model,
                "messages": [{"role": "user", "content": PROMPT}],
                "max_tokens": max_tokens,
                "temperature": 0.0,
            }).encode(),
            headers={"Authorization": "Bearer " + key,
                     "Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=120) as resp:
            body = json.load(resp)
        content = (body["choices"][0]["message"].get("content") or "").strip()
        return f"{time.time() - t0:.1f}s content={len(content)} chars"
    except Exception as e:
        return f"{time.time() - t0:.1f}s ERR {type(e).__name__}: {str(e)[:90]}"


def main():
    argv = sys.argv[1:]
    models = [a for a in argv if not a.startswith("--")]

    def opt(name, default):
        return argv[argv.index(name) + 1] if name in argv else default

    base = opt("--base", "https://integrate.api.nvidia.com/v1")
    rounds = int(opt("--rounds", "3"))
    max_tokens = int(opt("--max-tokens", "1024"))
    if not models:
        sys.exit(__doc__)
    key = load_key()
    with ThreadPoolExecutor(max_workers=4) as ex:
        for model, results in zip(
            models,
            ex.map(lambda m: [probe_once(m, base, key, max_tokens) for _ in range(rounds)], models),
        ):
            filled = sum(1 for r in results if "content=0" not in r and "ERR" not in r)
            print(f"{model} ({filled}/{rounds} непустой content): " + " | ".join(results))


if __name__ == "__main__":
    main()
