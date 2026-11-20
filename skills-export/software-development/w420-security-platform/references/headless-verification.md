# Headless verification recipe for W420 phases (no DISPLAY / no Xvfb on this host)

Order matters — run all, capture real output, only then claim done:

```bash
source ~/build/env.sh && cd /home/thomas/TorquemadaAGI

# 1. unit tests (whole lib)
cargo test -p w420 --lib            # expect: all pass — the suite must stay fully green with no standing known-failures; the passed-count grows as tests are added, so check the count against the previous phase rather than a hardcoded number; if a test fails, name it explicitly and fix it
cargo test --workspace              # full workspace, PLAIN — `-- --count=1` is rejected by the tts-rust bin test harness ("Unrecognized option: 'count'") and fails the whole run; use per-crate `--lib` if a flag is needed

# 2. targeted module tests
cargo test -p w420 --lib -- firewall siem edr emergency voice

# 3. release build
cargo build --release               # must exit 0; binary: /home/thomas/build/cache/cargo-target/release/w420

# 4. frontend syntax + HTML balance
cd app/dist
for f in *.js; do node --check "$f" || echo "JS FAIL $f"; done
python3 - <<'PY'
h = open('index.html').read()
assert h.count('<div') == h.count('</div>'), 'div imbalance'
assert h.count('<section') == h.count('</section>'), 'section imbalance'
PY

# 5. live kernel / NVIDIA / voice tests (marked #[ignore]) — run explicitly, keep output
cargo test -p w420 --lib <name> -- --ignored --nocapture   # e.g. live_siem, live_apply_revert_profile

# 6. sidecar health (voice server on 8420)
curl -s http://127.0.0.1:8420/health
TOK=$(grep -oP 'W420_TTS_TOKEN=\K.*' ~/.w420/tts.env)
curl -s -X POST http://127.0.0.1:8420/speak -H "X-W420-Token: $TOK" \
  -H 'Content-Type: application/json' -d '{"text":"тест","lang":"ru"}' -o /tmp/t.wav -w '%{http_code} %{size_download}\n'

# 7. nft live check (works unprivileged after setcap)
nft list table inet w420_fw 2>&1 | head -5   # error 'No such file' = table absent (OK, not a failure)
```

Rules:
- A phase is "verified" only with the real outputs above in hand — no "should work" claims.
- Kernel-touching tests must clean up after themselves (delete the test table) so the host is left unchanged.
- Long cargo runs (>600 s) get auto-promoted to background processes — then poll with `process_manage` (`action=wait/poll`, session_id from the start message) instead of re-running the same command.
- A terminal command blocked on user approval that times out must NOT be retried or rephrased into the same outcome — wait for the user to respond. Prefer short single-purpose commands over long `&&`-chains (heredocs and compound probes are the usual approval triggers).
- Then write `<phase>-report.md` in the repo root and send it: `hermes --profile cathedral send --to telegram:-1004431090317:252 "MEDIA:/home/thomas/TorquemadaAGI/<phase>-report.md"` (expect `sent`; one file per call).
