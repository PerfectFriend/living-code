# Full audit recipe for ~/TorquemadaAGI (headless host, no DISPLAY)

Run top to bottom, keep real outputs, classify every finding as **broken** (regression/stale artifact) / **dead** (written, not wired) / **unbuilt** (planned, not implemented) — never report unbuilt as a defect. Report in Russian; send as MEDIA to topic 252.

## 1. Build & tests
```bash
source ~/build/env.sh && cd /home/thomas/TorquemadaAGI
cargo test --workspace                 # plain — `-- --count=1` is rejected by the tts-rust bin harness
cargo build --release                   # must exit 0
```

## 2. Wiring cross-check (3 ways, scripted — a mismatch compiles fine and 404s only at runtime)
```python
import re, os
src = "app/src-tauri/src"; dist = "app/dist"
cmd = {m.group(1): f for f in os.listdir(src) if f.endswith(".rs")
       for m in re.finditer(r"#\[tauri::command\]\s*(?:pub\s+)?(?:async\s+)?fn\s+(\w+)",
                            open(os.path.join(src, f)).read())}
lib = open(os.path.join(src, "lib.rs")).read()
body = re.search(r"generate_handler!\[(.*?)\]\s*\)", lib, re.S).group(1)
handler = {e.strip().split("::")[-1] for e in body.split(",") if e.strip()}   # root commands register BARE — take last segment
assert set(cmd) == handler, (set(cmd) ^ handler)                              # fns vs handler
jsall = "\n".join(open(os.path.join(dist, f)).read() for f in os.listdir(dist) if f.endswith(".js"))
inv = set(re.findall(r'inv\(\s*[\'"]([\w]+)[\'"]', jsall))
assert inv <= handler, inv - handler                                           # every inv resolves
html = open(os.path.join(dist, "index.html")).read()
ids_html = set(re.findall(r'id="([\w-]+)"', html))
ids_js = set(re.findall(r'\$\("([\w-]+)"\)', jsall)) | set(re.findall(r"getElementById\(['\"]([\w-]+)", jsall))
assert ids_js <= ids_html, ids_js - ids_html                                   # every looked-up id exists
scripts = re.findall(r'<script[^>]+src="([^"]+)"', html)
assert all(os.path.exists(os.path.join(dist, s)) for s in scripts)
assert html.count("<div") == html.count("</div>") and html.count("<section") == html.count("</section>")
for f in os.listdir(dist):
    if f.endswith(".js"): os.system(f"node --check {dist}/{f}")
# dynamic inv prefixes: every 'xxx_' prefix literal used with inv( must cover registered commands
```
Unreferenced commands (in handler, never `inv`'d, not even by prefix) are **dead-from-UI** — list them per module; some are legitimately backend-only (called from Rust/CLI) — check for other consumers before calling dead.

## 3. Security & quality grep sweeps (whole tree, skip node_modules/target/rpmbuild)
- Secrets: `(nvapi-[A-Za-z0-9_-]{8,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{12,}|BEGIN [A-Z ]*PRIVATE KEY)` and `(?i)(password|token|api_key)\s*[:=]\s*['"][^'"]{4,}['"]` — test fixtures in `#[cfg(test)]` are fine; anything else is a finding (report shape, never the value).
- SQL injection: any `execute/prepare/query_row/query` call containing `format!` — must be zero; params only.
- `\b(TODO|FIXME|XXX|HACK)\b` — expected zero in this repo.
- `panic!`/`unwrap()` census — mostly `lock().unwrap()` and tests is acceptable; flag `unwrap()` on I/O in prod paths.
- Security-review invariants: every destructive command (`rat_power`, `rat_log_clear`, `rat_service_control`, `fw_isolate_host`, `fw_profile_apply`, `emergency_*`, `vpn_peer_revoke`, `patch_deploy`) must be gated by BOTH a hardened flag AND an explicit confirm, and must write an audit row — grep each name and check the gates; `grep -rn "0.0.0.0" app/src-tauri/src/madre.rs` must be empty (honeypot bind = loopback from config); a bare `udp dport 53 accept` in generated rules is a finding (allow only `/etc/resolv.conf` resolvers); `app/src-tauri/binaries/SHA256SUMS` must exist and be checked by `SETUP.sh`; a hardcoded login name in `scripts/*.sh` is a finding — expect `$TARGET_USER`.

## 4. Artifact freshness (packaging goes stale silently)
```bash
ls --time-style=+%F_%T -l packaging/*.deb packaging/*.iso app/dist/index.html app/dist/*.js
# any artifact OLDER than the newest app/dist file = stale payload → rebuild deb/rpm (no ISO in RC1)
dpkg-deb -c packaging/w420_*.deb | grep -c 'dist/dist'     # must be 0 (nested staging copy)
dpkg-deb -c packaging/w420_*.deb | grep <newest-js-file>   # fresh UI really inside
bash -n scripts/SETUP.sh scripts/root_setup.sh
```
RC1 ships NO ISO (`build_iso.sh` is a stub by decision) — verify the install path instead: `SETUP.sh` must fail fast on missing mandatory deps, create autostart only with `--autostart`/`W420_AUTOSTART=1`, and run `sha256sum -c SHA256SUMS` over `app/src-tauri/binaries/`.

## 5. Runtime state
`ls ~/.w420/` (expect per-domain `*.db`, configs, tts-server), `curl -s -m 5 http://127.0.0.1:8420/health` (empty answer = voice server down; the app spawns it via `tts_start`), stray test files in `~/.w420/` (e.g. `*.py`, `test_*.pcap`) = hygiene note.

## 6. Plan-vs-code naming drift
Extract backticked command names from `EVOLUTION_PLAN.md`, diff against registered commands. Renames are doc debt, not missing features — map old→new name (`pki_ca_create`→`pki_ca_init` style) or fix the plan; a name with NO equivalent anywhere is a real gap.

## 7. What CANNOT be verified headless — say so explicitly
GUI clicks in the Tauri window, ISO boot on VM/hardware, TTS autostart on app launch. Everything else above is executable proof.
