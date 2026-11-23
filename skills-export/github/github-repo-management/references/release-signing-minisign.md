# Signing GitHub Release assets with minisign

Pattern: sign ONE manifest (`SHA256SUMS`), not every asset. Public key is committed; the private key lives only as a base64 GitHub Actions secret.

## One-time key generation (local, once)

```bash
mkdir -p keys
MINISIGN_BATCH=yes minisign -G -p keys/<project>-release-minisign.pub -s /tmp/<project>-release.key
# commit ONLY the .pub; keep the .key out of the repo (store the base64 in the secret, below)
base64 -w0 /tmp/<project>-release.key > ~/.hermes/secrets/<project>-release.key.b64
```

Use an empty key password (`MINISIGN_PASSWORD=''` at sign/verify time) — the secret storage is the protection; an unencrypted key file never enters the repo or chat.

```bash
gh secret set MINISIGN_SECRET_KEY --repo OWNER/REPO < ~/.hermes/secrets/<project>-release.key.b64
```

## CI step (in the publish job, before the release action)

```yaml
- name: 'Sign release assets (minisign)'
  env:
    MINISIGN_SECRET_KEY: ${{ secrets.MINISIGN_SECRET_KEY }}
    MINISIGN_PASSWORD: ''
  run: |
    set -e
    sudo apt-get update -qq && sudo apt-get install -y -qq minisign
    echo "$MINISIGN_SECRET_KEY" | base64 -d > /tmp/release.key && chmod 600 /tmp/release.key
    cd dist
    find . -maxdepth 1 -type f ! -name 'SHA256SUMS*' -exec sha256sum {} + > SHA256SUMS
    minisign -S -s /tmp/release.key -m SHA256SUMS -x SHA256SUMS.minisig
    minisign -V -p ../keys/<project>-release-minisign.pub -m SHA256SUMS -x SHA256SUMS.minisig
    cd ..
    cp dist/SHA256SUMS dist/SHA256SUMS.minisig .
```

Then add `SHA256SUMS` and `SHA256SUMS.minisig` to the release action's `files:` list. If `MINISIGN_SECRET_KEY` is unset the step fails — that is intentional: no unsigned release.

## User-side verification script (`scripts/verify-release.sh`)

```bash
gh release download "$TAG" --pattern 'SHA256SUMS*'
MINISIGN_PASSWORD='' minisign -V -p keys/<project>-release-minisign.pub -m SHA256SUMS -x SHA256SUMS.minisig
gh release download "$TAG"   # all assets
sha256sum -c SHA256SUMS
```

## Pitfalls

- Sign the manifest, not each binary: N assets = N signatures and N chances for a mismatch; one `SHA256SUMS` covers all and `sha256sum -c` verifies them.
- Never print or commit the private key — base64 goes only into the repo secret; local copy under `~/.hermes/secrets/`.
- `minisign -V` must run against the COMMITTED `.pub` from the same tag, otherwise a swapped key verifies a swapped signature.
- Emoji + colon in a step `name` breaks YAML — always single-quote such names.
