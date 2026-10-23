---
name: superguard-secret-exposure-paths
description: "Use when touching notifier/actuator/camera config endpoints in SuperGuard — which credential fields leak through which response, and the masking convention to keep."
---

# SuperGuard: credential exposure paths

## The convention

`app/core/encryption.py` owns three names:

- `MASK` (`"********"`) — what a client sees instead of a stored secret.
- `MASKED_SENTINELS` — values meaning "unchanged" on a write. A masked or
  empty credential must never overwrite the stored one.
- `notifier_secret_fields()` — the notifier credential keys, in one place so
  the write, read and send paths cannot drift.

Endpoints call `_masked(...)` / `_mask_secrets(...)` and decrypt only at the
moment a credential is actually used (Tuya call, Telegram send).

## Why encrypt at all if the API masks?

The DB is the thing that gets copied around. `superguard.db` gets backed up,
migrated, and hand-inspected during device work. Actuator and notifier
credentials are Fernet-encrypted at rest precisely so that copy is not a
credential dump.

## Field map

| Model | Column | Status |
|---|---|---|
| `Actuator.config` | `local_key`, `password` | encrypted at rest, masked in API |
| `Actuator.config` | `ip`, `device_id`, `mac`, `port` | routing — plaintext by design |
| `Notifier.config` | `bot_token`, `api_token`, `api_key`, `auth_token`, `password`, `smtp_pass`, `account_sid`, `access_key`, `secret` | encrypted at rest, masked in API |
| `Notifier.config` | `chat_id`, `parse_mode`, host/topic routing | plaintext by design |
| `Camera.stream_url` | full RTSP URL | **still contains user:pass in plaintext** |
| `Camera.password_hash` | hash only | fine |

## Open item: Camera.stream_url

`CameraResponse.stream_url` is returned as stored, and the stored URL embeds
`rtsp://user:pass@host/...`. The dashboard needs it for `<video src>`, so
masking it would break playback outright — do not "fix" this by blanking the
field.

The real fix is to stop handing out the credential at all: publish each
camera through MediaMTX (HLS/WebRTC on :8888, already proxied at
`/stream/`) and give the browser a URL with no embedded secret. `mediamtx.yml`
is in place and `nginx.conf` already proxies `/stream/`, so the infrastructure
exists — but switching playback over needs a live camera to verify against,
and must not be done blind.

Until then: treat `stream_url` as sensitive. Do not log it, do not put it in
error messages, and do not expose the API without auth.

## Migrations

`scripts/encrypt_notifier_secrets.py` moves plaintext notifier credentials to
ciphertext in place. It is idempotent — it recognises Fernet's `gAAAAA` prefix
and the legacy `plain:` marker and skips them. Takes a `.bak_encrypt_notifiers`
backup first; `*.bak_*` is gitignored, which matters because that backup
holds the plaintext.
