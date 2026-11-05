---
name: w420-security-platform
description: "Use when adding modules to the W420 security desktop app."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [w420, tauri, rust, security-os, soc, siem, edr, nftables, voice]
---

# W420 — cyber-defense platform (w420-install)

## When to Use
Any task that touches `/home/thomas/w420-install`: adding an EVOLUTION_PLAN phase, a new Rust module/command, a UI card, a `~/.w420` sidecar, a cron, or a phase report. Also when verifying changes on this headless host.

Class-level rules for any session that adds a phase/module to the W420 security desktop app (Tauri v2 + Rust backend, thin JS client, `~/.w420` sidecars, headless verification, phase reports to Telegram topic 252). The project evolves in phases (EVOLUTION_PLAN.md); each phase = new Rust module + thin UI card + tests + live verification + a report.

## Layout (fixed)
- Repo: `/home/thomas/w420-install` (NOT a git repo). App: `app/src-tauri` (Rust lib, one module per domain) + `app/dist` (thin client: `index.html` + one `.js` per feature, invoke-only, no business logic in JS).
- Build: `source ~/build/env.sh && cd /home/thomas/w420-install && cargo build --release` → binary at `/home/thomas/build/cache/cargo-target/release/w420`.
- All runtime state under `~/.w420/`: per-domain SQLite DBs (`*.db`), configs (`*.json`), tokens (`*.env`, chmod 600, never in git/chat/logs), sidecars (`~/.w420/<svc>/` with own `.venv`, e.g. `tts-server/`). NEVER `/opt` — not user-writable.
- Voice server: `~/.w420/tts-server`, FastAPI on `127.0.0.1:8420`, all endpoints except `/health` need header `X-W420-Token`; engine selected by `tts_engine` in `~/.w420/tts.json` (`espeak` prod / `vibevoice` optional / `auto` = vibevoice if model present else espeak fallback). STT = faster-whisper.
- Reports: every phase report as a `.md` file sent via the `send-report-to-bot` skill (`hermes --profile cathedral send --to telegram:-1004431090317:252 "MEDIA:<abs path>"`, expect `sent`). Periodic jobs via `cronjob_manage`, one per concern.

## Module conventions (copy this shape)
- `pub struct XManager { db: Mutex<PathBuf>, ... }` with `new()` that creates `~/.w420/x.db` + schema (`CREATE TABLE IF NOT EXISTS …`); register with `.manage(x::XManager::new())` and every command in `generate_handler!`.
- Tauri command signatures need the explicit lifetime: `fn cmd(mgr: tauri::State<'_, XManager>)`. Prefer self-contained commands (no State) when possible — open `AIProviderDB`, read providers/keys into Vecs, DROP the rusqlite connection before any `.await` (rusqlite `Connection` is `!Send` and will not compile across await points).
- Pure builder functions (`build_rules(...) -> String`) for anything kernel/config-shaped; unit-test the text. Live kernel/NVIDIA/voice tests go in `#[ignore]`d tests, run manually: `cargo test -p w420 --lib <filter> -- --ignored --nocapture`.
- Tests: `tempfile` is NOT a dependency — build temp dirs as `std::env::temp_dir().join(format!("w420_<mod>_test_{}_{}", process::id(), atomic_counter))`; tests in one process share the pid, so each test needs its own counter suffix.
- sysinfo 0.30: the `*Ext` traits are gone — call `sys.refresh_processes_specifics(ProcessRefreshKind::everything())`; `Process::name()` returns `&str` (no `to_string_lossy`).
- `ss -tunp` columns: 0=Netid 1=State 2=Recv-Q 3=Send-Q **4=Local 5=Peer 6=Process** (`users:(("name",pid=N,fd=M))` → parse `pid=` and the quoted name).
- rusqlite gotchas: `.optional()` needs `use rusqlite::OptionalExtension;`. Opening a `Connection` on a path creates a 0-byte file — before querying a table owned by another module, check `sqlite_master` for its existence (a missing table is an error, not empty).
- Parsing system text: never split `apt history.log` `Upgrade:` lines on `", "` — versions inside parens contain it too; split chunks on `"), "` first, then `" ("`. In `apt list --upgradable`, current version is the fixed offset after `"[upgradable from: "`.
- Config-block editing (e.g. WireGuard `[Peer]` blocks): when removing a block, drain it in ALL paths — if the drop branch returns without draining, the next block accumulates into it and gets dropped too.
- Process-kill guards (EDR): never kill pid≤1 or the server's own pid; `is_external` excludes RFC1918/loopback/link-local — unit-test the predicate, not just the happy path.
- UI: inject a `<div class="card live">` into the existing section of `index.html` + one new `<script src="x.js">`; never redraw the interface. After edits: `node --check` every touched js and check HTML balance (`count('<div') - count('</div>') == 0`, same for `<section>`).

## Root access & AppArmor (see references/root-access.md)
- Privileged binaries are whitelisted in `scripts/root_setup.sh`: setcap (`cap_net_raw,cap_net_admin+ep` on tcpdump, `cap_net_admin+ep` on nft) + `/etc/sudoers.d/w420` NOPASSWD (nft, tcpdump, wg, wg-quick, ip, apt-get, apt, `cat /var/log/apt/history.log`). **Whenever a new module shells out to a privileged binary, add it to BOTH lists and tell the user to re-run `sudo bash scripts/root_setup.sh` once** — the running sudoers file is what matters, editing the script alone changes nothing until re-run.
- The AppArmor profile `usr.bin.tcpdump` allows writes ONLY under `/tmp` — so pcap capture must write to a temp file in `/tmp` and then `std::fs::copy` into `~/.w420` (never point tcpdump directly at `~/.w420`, even with `sudo -n`). root_setup.sh also ships the local override that permits `~/.w420/**` after re-run.
- Never `sudo -v` in a background PTY — it blocks waiting for a password that never arrives. Root setup is always the user-run script.

## Voice engines (see references/voice-engines.md)
- TTS/STT must work out of the box — prod engine is `espeak-ng` (zero-config, CPU-only headless). Engine is chosen by `tts_engine` in `~/.w420/tts.json`; after changing it, restart the server and verify with real `curl` (`/health` shows the engine, `/speak` must return HTTP 200 WAV).
- Do NOT burn a session forcing VibeVoice on a CPU-only host with ~4 GB free RAM — it OOM-kills even in bf16. Enable it only with ≥8 GB RAM / a GPU (or GGUF q4_k); otherwise stay on espeak.

## Headless verification (this box has NO DISPLAY/Xvfb — never launch the GUI)
Full procedure in `references/headless-verification.md`. Short order: `cargo test -p w420 --lib` (unit) → `cargo build --release` (exit 0) → `node --check` + HTML balance → run the relevant `#[ignore]` live test for kernel/NVIDIA/voice paths → send the phase report.

## Standing user preferences
- Reports and user-facing comments in Russian; reports as MEDIA documents, one file per send call.
- Code beautifully written and commented in Russian.
- API keys: AES-256-GCM encrypted at rest (`ai_providers.db`); never sent to the frontend — only a backend-computed mask `…last4`. NVIDIA keys are loaded from the Obsidian vault `LLM-API-KEYS.md`; default model `mistralai/mistral-large-4-1t-a52b`, endpoint `https://integrate.api.nvidia.com/v1` (note: reply arrives in `reasoning_content`, `content` is null).
- Never take a sudo password in chat/logs — root setup goes through `scripts/root_setup.sh`, run by the user; the app must work unprivileged via setcap/sudoers NOPASSWD (see `nftables-firewall-automation`).
- User demands proof: never claim something works without real tool output (tests, curl, nft list, cargo exit codes).
- "Проект ещё в разработке" statements from the user are a map of unfinished work, not a bug report — classify findings as broken (regression) / dead (written, not wired) / unbuilt (planned, not implemented); never report unbuilt as a defect.

## References
- `references/headless-verification.md` — exact commands to verify a phase without a display (tests, build, JS/HTML checks, live-test invocation).
- `references/root-access.md` — setcap/sudoers/AppArmor recipe for privileged binaries, the tcpdump-/tmp workaround, and the re-run root_setup.sh rule.
- `references/voice-engines.md` — TTS/STT engine selection, health/speak verification, and the VibeVoice resource verdict.
