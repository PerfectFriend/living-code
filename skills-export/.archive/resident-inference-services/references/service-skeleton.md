# Service / unit / client / guard recipe

Concrete pieces for a resident inference service. Adapt names; the shape is what matters.

## Service skeleton (stdlib only, binds localhost)

```python
STATE = {"model": None, "last_use": time.time(), "calls": 0,
         "loads": 0, "unloads": 0}
LOCK = threading.RLock()
IDLE = float(os.environ.get("IDLE_UNLOAD_S", "7200"))

def load_model():
    """Under LOCK. Build + REAL warm-up inference (constructors are lazy)."""
    if STATE["model"] is not None:
        return STATE["model"]
    model = build_model()
    model.predict(WARM_INPUT)          # <- this is what actually reads the weights
    STATE["model"], STATE["loads"] = model, STATE["loads"] + 1
    return model

def unload_model(reason):
    """Under LOCK. Return memory to the OS, not just to the allocator."""
    STATE["model"] = None
    gc.collect()
    try:
        ctypes.CDLL("libc.so.6").malloc_trim(0)
    except Exception:
        pass
    STATE["unloads"] += 1
    log_to_stderr(f"unloaded: {reason}, rss={rss_mb()} MB")

def watchdog():
    while True:
        time.sleep(30)
        if STATE["model"] and time.time() - STATE["last_use"] > IDLE:
            with LOCK:
                unload_model("idle")
```

- Log to **stderr** from load/unload/watchdog: the request path captures stdout to parse the
  wrapped CLI's JSON, and stray prints corrupt it.
- `/call` acquires the lock with `LOCK.acquire(timeout=...)` and returns a `busy` error on
  timeout; log any call whose `took_ms` exceeds ~30 s.
- `/health` must be lock-free so it answers while a long call is in flight — that is what
  makes "server idle but client waiting" diagnosable.
- Never respawn the model per request, and never run the wrapped `main()` in the HTTP thread
  without the guard flag (see the self-call deadlock in SKILL.md).

## systemd user unit

```ini
[Unit]
Description=Resident inference service
After=default.target

[Service]
Type=simple
WorkingDirectory=%h/project
Environment=IDLE_UNLOAD_S=7200
Environment=OMP_NUM_THREADS=8
Nice=5
MemoryMin=2G          # protect residency (memory.low)
MemoryMax=4G          # hard safety net only
Restart=always
RestartSec=5
ExecStart=%h/project/venv/bin/python %h/project/scripts/service.py

[Install]
WantedBy=default.target
```

Install by keeping the unit in the repo and symlinking it into `~/.config/systemd/user/`,
so the running config is reviewable in git:

```bash
ln -sf "$PWD/systemd/<svc>.service" ~/.config/systemd/user/<svc>.service
systemctl --user daemon-reload && systemctl --user enable --now <svc>.service
systemctl --user show <svc> -p MemoryMin -p MemoryMax -p LimitMEMLOCK --value
```

`daemon-reload` is required after editing the unit — a `restart` alone keeps the old limits.

## Verifying the memory policy without waiting hours

```bash
mkdir -p ~/.config/systemd/user/<svc>.service.d
printf '[Service]\nEnvironment=IDLE_UNLOAD_S=60\n' > ~/.config/systemd/user/<svc>.service.d/test-idle.conf
systemctl --user daemon-reload && systemctl --user restart <svc>
curl -s -X POST localhost:PORT/call -d '{"text":"ping"}' -H 'Content-Type: application/json' >/dev/null
curl -s localhost:PORT/health        # loaded=true, unload_in_s=60
sleep 80
curl -s localhost:PORT/health        # loaded=false, unloads=1, rss collapsed
curl -s -X POST localhost:PORT/call -d '{"text":"ping"}' -H 'Content-Type: application/json'
curl -s localhost:PORT/health        # loads=2 — lazy reload proven
rm -f ~/.config/systemd/user/<svc>.service.d/test-idle.conf && rmdir ~/.config/systemd/user/<svc>.service.d
systemctl --user daemon-reload && systemctl --user restart <svc>
```

## Client side: transparent, with fallback

```python
def try_service(argv, payload) -> str | None:
    try:
        req = urllib.request.Request(f"{URL}/call",
              data=json.dumps({"argv": argv, "text": payload}).encode(),
              headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            data = json.loads(resp.read())
    except (urllib.error.URLError, OSError, ValueError):
        return None                      # service down -> silent fallback to local path
    return data.get("stdout") or None
```

- Gate it on both `--no-service` absent **and** an env marker unset (`WARM=1` → in service,
  skip) — that pair is the deadlock guard.
- The server side must strip the marker question by appending `--no-service` to the argv it
  hands the wrapped CLI.

## Parity check (run after any change to shared logic)

```bash
<venv>/bin/python scripts/bridge.py <mode> --file input.txt | tee /tmp/warm.json
<venv>/bin/python scripts/bridge.py <mode> --file input.txt --no-service | tee /tmp/cold.json
diff /tmp/warm.json /tmp/cold.json && echo "identical"
```

## Guard timer (protects the service and the desktop)

`Type=oneshot` service + `OnUnitActiveSec=10min` timer; the script
(a) sweeps the age-based temp junk, (b) trims the mount above a size threshold,
(c) under low `MemAvailable` posts to the service's own `/unload`,
(d) reports orphaned processes (PPID=1, large, idle) without killing by default.
Keep thresholds in `Environment=` lines so they are tunable without editing code.
