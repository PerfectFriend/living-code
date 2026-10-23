---
name: resident-inference-services
description: "Use when a heavy local model must stay warm 24/7."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [inference, systemd, keep-warm, memory, oom, tmpfs, cgroup, onnx, vulkan, amd-igpu]
    related_skills: [local-ai-stack, python-local-services, system-disk-cleanup]
---

# Resident inference services

Serving a local model (or any heavy worker) as an always-ready service instead of spawning
it per request. Applies when a caller would otherwise pay model-load on every invocation.

Evidence this is worth it: cold CLI call 6.9 s vs **0.18–0.36 s** once resident, with a
2-hour idle unload that returns ~1.2 GB to the OS and costs 0.5 s to reverse.

## Procedure

1. **Measure the cold path before building anything.** Time one full invocation and split
   it into load vs compute. If load is not dominant, stop — a plain script is fine. Load
   time also tracks machine load: the same checkpoint took 4.6 s idle and 100 s on a busy
   box, so measure both.
2. **Run the service under `systemd --user`**, `Restart=always`, with
   `loginctl enable-linger <user>` so it survives logout. **Never launch it with `nohup`
   from an agent session** — children die with the session backend and take the warm state
   with them. One-off heavy jobs: `systemd-run --user --collect --unit=<name> bash -c '<cmd> > /tmp/job.log 2>&1'`.
3. **Service internals** (full skeleton in `references/service-skeleton.md`):
   one model instance behind a single `threading.RLock` (CPU inference must serialize and
   one lock keeps peak memory flat); `GET /health` exposing `loaded`, `rss_mb`, `idle_s`,
   `unload_in_s` and counters; `POST /warm`, `POST /unload`, `POST /call`; bind `127.0.0.1`
   only — a local model service with no auth must never listen on `0.0.0.0`.
4. **Warm it with a real inference.** Model wrappers often construct without reading
   weights (RSS stays ~200 MB); a warm-up call on the production code path is what actually
   loads the checkpoint.
5. **Reuse the caller's own entry point instead of re-implementing it.** Import the CLI by
   path (`importlib.util`), monkeypatch only its cold "build model" hook to return the warm
   instance, and run its `main()`. Mode logic, post-processing and error strings then cannot
   drift between warm and cold paths.
6. **Make callers thin clients with a fallback.** Try the service, fall back to in-process
   execution on any connection error, and keep an escape hatch (`--no-service`, `WARM=0`).
   Verify once — and after any change to shared logic — that warm and local outputs are
   byte-identical.
7. **Set the idle-unload policy** (daemon watchdog, poll ~30 s): drop the model when
   `now - last_use > IDLE_UNLOAD_S` (default 7200 s). After `del model; gc.collect()` call
   `ctypes.CDLL("libc.so.6").malloc_trim(0)` — glibc does not return arenas on its own;
   measured 1734 → 495 MB RSS. The next request reloads lazily (fast while the checkpoint is
   still in page cache).
8. **Verify the policy by shortening the TTL, not by waiting.** Drop-in
   `~/.config/systemd/user/<svc>.service.d/test-idle.conf` with `Environment=IDLE_UNLOAD_S=60`,
   restart, one call, wait past the TTL, `GET /health` → expect `loaded=false`, `unloads=1`,
   collapsed RSS; next call → `loads=2` and full speed. Remove the drop-in afterwards.
9. **Protect residency and add a guard.** `MemoryMin=` (memory.low) to keep weights in RAM,
   `MemoryMax=` only as a hard safety net, and a periodic watchdog that unloads the model
   under low `MemAvailable` rather than letting the kernel OOM-kill something unrelated.
   Details: `references/node-memory-policy.md`.

## Pitfalls

- **Self-call deadlock — the signature is unmistakable:** `GET /health` answers instantly
  while every POST hangs forever, the call counter never increments, and the journal shows
  `BrokenPipeError` when the response is finally written. Cause: the wrapped CLI itself
  calls the warm service, so the service's inner `main()` posts back into the service and
  waits on the lock it already holds. Fix both ways round: append `--no-service` to the
  inner argv *and* set an env marker the client honours, because either check alone can be
  bypassed.
- **Never set `MemoryHigh` on a model-server cgroup.** The soft limit makes the kernel
  evict the weights, so every call re-reads the checkpoint from disk: measured 9217 major
  page faults and 300+ s for a call that normally takes 0.2 s. `mlockall(MCL_CURRENT)`
  commonly fails with ENOMEM under torch (large arenas) — keep it best-effort, never depend
  on it.
- **A wedged lock must not wedge the API**: acquire the lock with a timeout and return a
  `busy` error instead of queueing forever, and log any call over ~30 s — that log is what
  localized the deadlock above.
- **Do not put a heavy temp footprint in `/tmp` on a box where `/tmp` is tmpfs** (it is
  RAM). An abandoned venv there once OOM-killed the desktop app, because the kernel picks
  OOM victims by `oom_score_adj` and Electron apps sit at 300. Check `free -h` **shared**
  and `df -h -t tmpfs` before blaming processes.
- **GPU VRAM is not the `Shmem` column.** `free -h` "shared" is tmpfs content; the GPU's
  real usage is `/sys/class/drm/card*/device/mem_info_vram_used`. Do not chase a video-memory
  leak that is actually a temp directory.

## CPU vs GPU port

When CPU cost is the problem and the only accelerator on the box is Vulkan (AMD iGPU, no
ROCm, no OpenCL ICD, and ONNX Runtime has no Vulkan EP), a warm CPU service beats a GPU port
that costs a day — port only when inputs are long (≥1000 tokens, where CPU hits seconds per
call) or throughput matters. The evidence, the ONNX export recipe that actually works, and
the IREE memory ceilings are in `references/gpu-port-verdict-amd-igpu.md`; keep the exported
artifact on disk so the next session does not restart the investigation.

## References

- `references/service-skeleton.md` — concrete service / unit / client / guard recipe, plus
  the commands used to verify warm state, idle unload and parity.
- `references/node-memory-policy.md` — tmpfs-vs-RAM triage, OOM post-mortem, cgroup policy,
  the memory fixes that actually free GBs, guard-script design.
- `references/gpu-port-verdict-amd-igpu.md` — accelerator inventory on the AMD iGPU
  workstation, ONNX export pitfalls and validation protocol, IREE/Vulkan pipeline and its
  memory blow-up, measured torch-vs-ORT numbers, dead ends not to retry.
