---
name: local-model-service-ops
description: "Use when a local model must stay warm for a protocol."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [local-model, warm-service, systemd, memory, oom, onnx, vulkan, igpu, cpu-inference]
    related_skills: [python-local-services, local-ai-stack]
---

# Local model service operations

Keeping a local model answering a protocol fast on a RAM-constrained workstation, budgeting the host's
memory so the desktop survives, and deciding honestly whether a GPU port is worth it.

## When to use

- A protocol/agent loop calls a local model through a CLI wrapper on every step and each call pays the
  checkpoint load.
- Memory is tight (iGPU shares system RAM; desktop + agents + models in one 15–24 GB pool).
- Someone asks "can we run this model on the GPU instead?" and a defensible answer is needed.

## 1. Warm resident service with idle unload

Shape: one long-lived HTTP service holds the model; callers go over localhost and fall back to
in-process when it is absent — the service must never be a hard dependency of the protocol.

- **Preload must be a REAL inference, not a constructor call.** Loaders are lazy; a flag set by the
  constructor lies (observed: "loaded in 0.0 s, RSS 216 MB" for a 1.3 GB artifact, so the first live
  call paid the whole load). Run one tiny predict inside the locked section, then report RSS.
- **Idle-unload policy:** watchdog thread every 30 s; when `now - last_use > IDLE_S` (default 7200 s)
  drop the model, `gc.collect()`, then `ctypes.CDLL("libc.so.6").malloc_trim(0)` — glibc does not
  return arenas on its own. Log before/after RSS to stderr so the policy is auditable.
- **Serve one request at a time** (module-level lock): a CPU-bound model gets slower, not faster, with
  parallel calls, and concurrency multiplies peak RSS.
- **Never set a tight `MemoryHigh`/`MemoryMax` on a unit holding multi-GB weights.** The cgroup evicts
  the weights and every request re-reads the checkpoint from disk (measured: 9217 major page faults,
  300+ s per call on a model that normally answers in ~1 s). Read `maj_flt` from
  `ps -o pid,rss,min_flt,maj_flt` — a big number means thrashing, not slow compute. Fix with headroom
  plus `LimitMEMLOCK=infinity` and `mlockall(MCL_CURRENT)` called AFTER the weights load (locking
  before load locks nothing).
- **Do not duplicate the caller's logic in the service.** Import the CLI module and run its own
  entrypoint under the lock: patch `sys.argv`, capture stdout with `contextlib.redirect_stdout`, and
  monkeypatch its cold model-builder to return the warm instance. One source of truth means the
  service cannot drift from the CLI's modes and post-processing when someone edits the CLI.
- **stdout discipline:** anything the service prints during a call lands in the captured buffer and
  corrupts the parsed result — send service logs and HTTP access logs to `sys.stderr`.
- **Client side:** try the service first, fall back to local on `URLError`/timeout, and keep an escape
  hatch (env `*_WARM=0` + CLI `--no-service`) to force the local path. Verify parity ONCE by diffing
  both outputs byte-for-byte before trusting the warm path in a protocol.
- **Bind `127.0.0.1` only** (a local model API has no auth) and expose `/health` with `loaded`,
  `rss_mb`, `idle_s`, `unload_in_s`, call/load/unload counters, pid, uptime — it is the only way to
  distinguish "warm and idle" from "stuck". Add `/warm` and `/unload` so a watchdog can manage
  residency without restarting the unit.
- **Unit hygiene:** keep the unit file in the repo and symlink it into `~/.config/systemd/user/`;
  `Restart=always`, `Nice=5`, and `loginctl enable-linger $USER` so user services survive logout.

## 2. Host RAM budget (iGPU / shared-memory boxes)

Size every heavy job against `MemAvailable`, never against `total`.

- **`/tmp` mounted as tmpfs IS RAM, and it shows up as `Shmem` in `/proc/meminfo`.** When `free` claims
  GB used that no process list accounts for, check `df -h -t tmpfs` + `du -sh /tmp/*` before blaming a
  process leak. Triage order: `free -h` → `grep Shmem /proc/meminfo` → `df -h -t tmpfs` →
  `du -sh /tmp/*` → per-process RSS (`ps -eo pid,ppid,etimes,rss,args --sort=-rss`). RSS totals far
  below `used` ⇒ shared/tmpfs memory, not a leak (measured: an abandoned 6.1 GB uv venv in `/tmp` left
  569 MB available and the kernel killed the desktop app).
- **Check the GPU before believing a "leaked VRAM" theory:**
  `cat /sys/class/drm/card*/device/mem_info_vram_used` (+ `mem_info_gtt_used`). A 780M desktop idles
  at 1–2 GB VRAM; an exited game may leave processes (`pgrep -af "steam|wine|proton"`) but does not
  hold VRAM after exit.
- **Move before you delete:** `mv /tmp/<junk> ~/.cache/venvs/...` frees the RAM instantly and keeps the
  work. Console scripts inside a moved venv still carry the old shebang — rewrite them or use `python -m`.
- **One heavy job at a time.** Two 3–5 GB model jobs started together on a 15 GB box get OOM-killed
  together, and the kill lands on the highest `oom_score_adj` (the desktop app, ~300) before your job.
- **Launch long jobs with `systemd-run --user`, never bare `nohup`.** Children of the agent's shell die
  with the backend; a transient user unit survives and lets you cap the job, not the machine:
  `systemd-run --user --collect --unit=<name> -p MemoryMax=4G bash -c '(...) > /tmp/job.log 2>&1'`, then
  `systemctl --user is-active <name>` / `journalctl --user -u <name>`. Put the redirect INSIDE the
  `bash -c` around the whole chain — a redirect on only the last command of an `&&` chain sends the
  rest to the journal and leaves your log empty.

## 3. Keep a reaper for this class of problem

A periodic guard beats manual rescue. Reference implementation: `~/LivingCode/orchestration/scripts/memory_guard.py`
+ `systemd/memory-guard.{service,timer}` — every 10 min it:

- sweeps `/tmp` by age (default 24 h) with an allowlist for `systemd-private-*`, `snap-private-tmp`,
  X11/ICE sockets, and trims the oldest entries when `/tmp` exceeds a size threshold;
- under memory pressure (`MemAvailable` below the threshold) asks the model service to `/unload` —
  unloading an idle warm model frees GB instantly with no data loss and is strictly cheaper than
  letting the OOM killer choose;
- reports orphaned processes from project dirs (PPID=1, old, low CPU) and kills them only with
  `KILL_ORPHANS=1`;
- defaults to report-only; `--apply` performs the deletions.

Write such guards report-first with an explicit deletion allowlist — a reaper that silently deletes
someone's working files costs more than the memory it frees.

## 4. Deciding on a GPU port (do the math, don't assume)

- **Measure the warm CPU baseline first.** If the production call already answers in tens of ms from a
  warm service, a GPU port is negative ROI — report that instead of building it. GPU work is justified
  by long inputs or batch throughput, not by "it's a GPU".
- ONNX export, numeric validation, the AMD/Linux runtime landscape (ORT has no Vulkan EP; IREE does)
  and the RAM blowup of ONNX import: `references/onnx-export-and-vulkan-offload.md`.
- State verified dead ends (e.g. pooled-embedding runtimes cannot serve models whose readout needs
  per-token logits) so the next session does not re-try them.
