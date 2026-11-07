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
- UI: inject a `<div class="card live">` into the existing section of `index.html` + handlers in the feature's `.js` (invoke-only wrappers); never redraw the interface. After edits: `node --check` every touched js and check HTML balance (`count('<div') - count('</div>') == 0`, same for `<section>`).
- New-module registration order (all three, or the command compiles but 404s at runtime — grep the command name in all three places to confirm): 1) create `app/src-tauri/src/<mod>.rs`; 2) `mod <mod>;` + `.manage(<Mod>Manager::new())` in `lib.rs` next to the other modules; 3) append every `#[tauri::command]` to the single `tauri::generate_handler![...]` list.
- Async live tests: `#[tokio::test]` is NOT usable in this lib's tests — write a sync `#[test] #[ignore]` wrapping the body in `tokio::runtime::Runtime::new().unwrap().block_on(async { … })`.
- rusqlite `query_map` returns `Result<MappedRows>` — use `if let Ok(rows) = q.query_map(params, f) { for r in rows.flatten() { … } }`. When a `match` has arms with different param counts, each arm's iterator type differs — put `.flatten().collect()` INSIDE each arm, not after the match.
- Never compare severity/priority strings in SQL (`?1 >= min_severity` is lexicographic — `'medium' >= 'high'` is TRUE). Map to a numeric rank in Rust and compare there.
- Before calling a helper in another module, grep it for `pub fn` — private helpers (e.g. `edr::ss_tunp`) won't compile cross-module. Run the command yourself (`std::process::Command::new("ss").args(["-tunp"])`) and feed the output to the pub parser (`edr::parse_ss`).
- Sidecar-scanning tests (gitleaks etc.) must be SELF-CONTAINED: create their own temp dir and plant the secret inside the test. gitleaks silently drops allowlisted example keys (e.g. the canonical `AKIAIOSFODNN7EXAMPLE` AWS example) and low-entropy matches — a test asserting on such a key fails with an empty findings array. Plant a high-entropy literal instead (e.g. a random-looking `ghp_…` token detected as rule `github-pat`; verify the literal against the real binary before committing to it).
- SOC/playbook modules: never auto-block or isolate loopback/empty IPs — guard with an `actionable_ip()`-style predicate and unit-test it. Dedupe incidents by a stable key (e.g. `(src_ip, title)`) before inserting. Playbook `auto` actions require `sev_rank(severity) >= sev_rank(min_severity)` computed in Rust (see the no-SQL-string-compare rule above). AI calls: read providers/keys into Vecs and DROP the rusqlite connection before `.await` (general rule — SOC chat/forecast/report follow it).
- If a terminal command is blocked pending user approval and times out, do NOT retry it and do NOT rephrase-and-rerun the same outcome — wait for the user; re-issue only after they respond. Split compound commands if one stage needs approval.

## Extending existing modules in place (polish stage)
- Gap audit first: to find promised-but-unwired functionality, grep every backticked command name in `EVOLUTION_PLAN.md` against the `tauri::generate_handler![...]` list in `lib.rs` — the diff is the work list. For an EXISTING module only step 3 of the registration trio applies (`mod` + `.manage` are already there): append the new commands to `generate_handler!`, then grep each command name in `lib.rs` to confirm it landed.
- Parse `generate_handler!` by splitting the bracket body on commas and taking the LAST `::` segment of each entry — commands defined in the crate root (`lib.rs` itself) are registered BARE (`tts_start`, not `mod::tts_start`), so a regex that requires a `mod::` prefix falsely reports root commands as unregistered.
- Cross-check wiring three ways after any command/UI change (script it, don't eyeball): (a) every `#[tauri::command] fn` name appears in the handler list; (b) every `inv("name")` — and every dynamic prefix like `inv('traffic_' + x)` — in `app/dist/*.js` resolves to a registered command, because an unmatched `inv` compiles fine and 404s only at runtime; (c) every id a JS file looks up (`$("id")`, `getElementById`) exists in `index.html`. Recipe: `references/w420-audit.md`.
- Before editing a card in `index.html`, grep the INLINE `<script>` blocks of index.html for the card's existing ids — decorative HUD cards double as live widgets (the THREAT MONITOR card's `#feed` is the audit-log feed and `#brief` fires the AGI brief from the inline script). Extend the card with NEW ids; never remove or rename ids the inline script references.
- serde naming: returned structs/`json!` keep Rust snake_case field names in JS (`diff.new_hosts`, `t.total_rx`); command ARGUMENTS are camelCase in JS (Tauri converts to snake_case params). Before writing the JS handler, grep the Rust `json!`/struct for the exact field names and match them — a mismatch compiles fine and only fails at runtime.
- rusqlite match arms: `query_map([s], …)` and `query_map([], …)` produce different iterator types — either collect inside each arm, or unify both arms with `rusqlite::params![s]` / `rusqlite::params![]` and collect once after the match.
- A closure returning `Result` from `query_map(…).flatten().collect()` as a tail expression hits E0597 (borrow of a local declared in the closure) — restructure into an explicit `for r in rows.flatten() { out.push(r); }` loop.
- `chrono::Datelike` (`.day()`, `.month()`, …) must be imported where used — inside the test fn when that is the only user.
- UI for an existing card: add the `<button>` inside the card's existing `.row` in `index.html` and wire the handler in that feature's `.js` (invoke-only); id-based actions (toggle/remove/resolve by numeric id) via a single `prompt("id …")` are an acceptable thin-client pattern. Then `node --check` every touched js file.
- Verify a patch to existing modules exactly like a new phase: full `cargo test -p w420 --lib` (run the whole suite, not only the module filter — the passed count must grow), `cargo build --release` exit 0, `node --check`, mark the stage DONE in `EVOLUTION_PLAN.md` with real outputs, send the phase report via `send-report-to-bot`.

## AI provider management (ai_providers.rs + app/dist/ai-provider.js)
- One feature = full lifecycle commands: add provider (name/type/endpoint; blank endpoint falls back to `ProviderType::default_endpoint()`) → add key (`encrypt_api_key` AES-256-GCM, return only the `…last4` mask) → `ai_provider_test` (live ping chat + `list_models`; return response text, latency ms, model count) → `ai_provider_list_models` → `ai_provider_set_models` (checkbox selection persisted into `ProviderConfig.models`) → `ai_provider_test_models` (per model: chat with `max_tokens: 48`, measure latency, `tokens_per_sec = tokens_used / elapsed_secs`, append to `model_stats` via `record_model_test`) → `ai_provider_model_stats(sort_by)` → `ai_providers_test_all` (fill an in-memory `KeyRotation` via `add_provider`/`add_key`, `test_all_keys_owned()`, then persist: `record_test_result` + `update_key_stats` + `mark_key_tested`, block key 30 min after 3 errors).
- For direct calls build `AnyProvider::from_config(&ProviderConfig)` and decrypt with `w420_ai::encryption::decrypt_api_key` inside the command only; read the DB in a sync block and DROP the connection before `.await` (general rule above applies).
- UI sorting is one pure function `sort_model_stats(vec, "name"|"latency"|"speed")` — latency ascending, tokens_per_sec descending — with a unit test per branch; never sort in JS.
- LIVE pitfall: `integrate.api.nvidia.com` `GET /models` lists the whole catalog (~84 entries) but chat to a model not enabled for the account key returns 404 «Not found for account». Live model tests must use the provider's SAVED `models` (known-good), never the first entries of `/models`; assert `any(success)` and print per-model errors in the test output.
- `ProviderInfo.provider_type` serializes as the Display string («NVIDIA NIM»), not the enum debug `Nvidia` — in tests locate the provider by that string or `name.contains("NVIDIA")`; comparing with `"Nvidia"` silently finds nothing.
- UI panel: render model checkboxes from `ai_provider_list_models` with saved `provider.models` pre-checked; render results as rows (✓/✗ model · latency · tokens · tok/s · preview/error); log box prepends lines. Run `node --check` on every touched JS file.

## Phase workflow (adding one EVOLUTION_PLAN phase)
Order: implement Rust module + UI card → verify headless (`references/headless-verification.md`) → mark the phase `**Статус: DONE**` in `EVOLUTION_PLAN.md` with what was built and what was verified (real outputs only) → write `phase<N>-<topic>-report.md` in the repo root → send it via the `send-report-to-bot` skill (MEDIA to topic 252, one file per call, expect `sent`). When the user says «продолжай разработку» / «продолжай», run the remaining phases back-to-back WITHOUT stopping between them until the last planned phase is done.

## Packaging artifacts (see references/packaging.md)
- `app/dist` changes do NOT rebuild artifacts by themselves — after any UI change re-run `build_deb.sh` + `build_rpm.sh` + `build_iso.sh`, or the shipped .deb/.rpm/ISO silently contain the old UI. Detect staleness by timestamp: artifact older than `app/dist/index.html` = stale.
- Staging must be cleaned before copying — `rm -rf` the staged `opt/w420/dist` (and `tts-server`) before `cp -r app/dist …`, otherwise a nested `dist/dist` and the previous UI ship inside the .deb. `build_deb.sh` does this; keep it.
- Verify the ARTIFACT, not the script: `dpkg-deb -c <deb> | grep <new-file>` must list the new frontend file, `rpm -qlp <rpm>` likewise. Pass a local base ISO to skip the multi-GB download: `build_iso.sh /path/to/base.iso <deb>`; result `packaging/w420-os-*.iso`, `file` must say "bootable".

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
- `references/root-access.md` — setcap/sudoers/AppArmor recipe for privileged binaries, the tcpdump-/tmp workaround, WireGuard sudoers/AppArmor pitfalls, and the re-run root_setup.sh rule.
- `references/voice-engines.md` — TTS/STT engine selection, health/speak verification, and the VibeVoice resource verdict.
- `references/local-pki.md` — openssl local-CA pitfalls (SAN baking, crlnumber, CN parsing) when touching the PKI module.
- `references/packaging.md` — .deb/.rpm/ISO/LUKS packaging recipe and its verification commands (Phase 16 shape).
- `references/w420-audit.md` — full-repo audit recipe: build/test, 3-way wiring cross-check, secrets & SQL grep sweeps, artifact-freshness check, broken/dead/unbuilt classification.
