# Release, signing & distribution recipe (NeXXuS Node)

Use when cutting a prototype/release tag. Goal: artifacts that self-verify and a distribution artifact with a clean secret scan. CI `.github/workflows/ci-release.yml` mirrors every step as jobs: `rust`, `tor`, `desktop`, `deb`, `appimage`, `android`, `windows` (cross-compiles `nexxusd.exe` via `x86_64-pc-windows-gnu`/mingw + PE smoke), `tor-integration` (runs the `#[ignore]`'d real-bootstrap arti test via `cargo test --release -p nexxus-node --features tor -- --ignored`, `timeout-minutes: 15`), then `release`.

## 1. Build

```sh
source ~/build/env.sh
cd ~/Projects/NeXXus-Node
CARGO_TARGET_DIR=$CARGO_TARGET_DIR_NEXXUS cargo build --release --bin nexxusd
cd nexxus-desktop && npm run build && CARGO_TARGET_DIR=$CARGO_TARGET_DIR_NEXXUS cargo build --release
```

`npm run build` BEFORE `cargo build --release` — the release binary embeds `src-tauri/gen` at build time (see SKILL.md pitfall). Verify: `grep -c "<ui-symbol>" src-tauri/gen/assets/index-*.js` ≥ 1.

## 2. Stage artifacts + sign

```sh
mkdir -p dist/release
cp $CARGO_TARGET_DIR_NEXXUS/release/nexxusd dist/release/nexxusd-linux-x86_64
# + nexxus-desktop, AppImage (scripts/build-appimage.sh), app-debug.apk
for f in dist/release/*; do
  openssl pkeyutl -sign -inkey <(printf '%s' "$(cat ~/.hermes/secrets/nexxus_release_signing_key.hex)" | xxd -r -p) \
    -rawin -in "$f" -out "$f.sig"   # or ed25519 sign via python cryptography
  echo "$(xxd -p "$f.sig" | tr -d '\n')" > "$f.sig"   # hex, one line
done
```

Private key: `~/.hermes/secrets/nexxus_release_signing_key.hex` (0600, never in repo). Public key is embedded as `RELEASE_PUBKEY_HEX` in `crates/nexxus-node/src/update.rs` — it is public by design, safe to commit.

## 3. Verify BOTH ways

- By the product itself: `nexxusd update --check --url file:///…/dist/release/nexxusd-linux-x86_64` → must print signature OK (file:// works through the same curl path as https).
- Independently (python `cryptography`): `Ed25519PublicKey.from_public_bytes(bytes.fromhex(RELEASE_PUBKEY_HEX))`, `vk.verify(sig, data)` for every artifact — proves the embedded pubkey matches the signing key.
- Tamper check: flip one byte in a copy → verify must raise.

## 4. E2E smoke on the release binary, scratch data dir

```sh
rm -rf $SCRATCH/e2e-node
NEXXUS_TOR=0 NEXXUS_DATA_DIR=$SCRATCH/e2e-node NEXXUS_API_TOKEN_FILE=$SCRATCH/e2e-node/api.token \
  exec $CARGO_TARGET_DIR_NEXXUS/release/nexxusd   # background, then:
python3 scripts/e2e_smoke.py     # 38/38 expected
pkill -x nexxusd
```

## 5. Squash mirror (canonical distribution artifact, per DEP-03/SECURITY.md)

```sh
rm -rf /tmp/nexxus-squash && mkdir -p /tmp/nexxus-squash
git archive main | tar -x -C /tmp/nexxus-squash
cd /tmp/nexxus-squash && git init -q . && git add -A && \
  git -c user.email=release@nexxus.local -c user.name="NeXXus Release" commit -q -m "<name> (squash mirror of main @ <short-sha>)"
```

Strict scan over the mirror (exclude doc pattern-names and test fixtures):
`grep -rInE "(api[_-]?key|secret|token|password)[\"' ]*[:=][\"' ]*[A-Za-z0-9+/_-]{16,}" …` → 0 real hits. Only intentional hits: the release PUBKEY constant and pattern names in security docs.

## 6. Tag, push, note

`git tag -f <tag> main && git push -q origin main && git push -q origin <tag>`, then a short note in `docs/releases/<tag>.md`: artifact table (name/size/verification), what was tested (workspace tests, desktop tests, clippy, e2e count, mirror scan), known boundaries.

## Pitfalls

- `git archive` of `main` includes everything tracked — run the strict scan on the EXTRACTED mirror, not on the worktree (worktree may have ignored local files with secrets).
- Sign AFTER the final binary build; re-signing after a rebuild invalidates old .sig files silently.
- `nexxusd update --check` downloads via curl — `file://` URLs are fine for local verification; real releases use https URLs.
- Never print or commit the private key; `git diff --cached` secret scan before every commit (SKILL.md hard rule).
