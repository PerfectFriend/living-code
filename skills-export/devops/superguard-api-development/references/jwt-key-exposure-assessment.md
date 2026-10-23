# The JWT key situation (resolved 2026-09-27)

## The finding that looked alarming and is not

`keys/private.pem` is committed in git history and in the `github/stable-working`
tip, which is how it reached GitHub. Before assuming a compromise, compare
fingerprints — presence is not exposure:

```
openssl sha256 < keys/private.pem | awk '{print $2}'                      # the live key
git show github/stable-working:keys/private.pem | openssl sha256          # what was pushed
```

On this machine they differ (`364cf91a…` local vs `9ecb134b…` on the remote).
The committed pair is self-consistent (its public key verifies its private key)
but it is **not** the pair the application uses: `app/core/security.py` loads
`settings.jwt_public_key_path` = `./keys/public.pem` from the working tree. An
attacker holding the committed key can forge nothing that this installation
accepts.

So: no key rotation was needed. The repo was private throughout, and the
exposed key was never the live one.

## When this logic would flip

Treat the committed key as live, and rotate, if any of these become true:

- the fingerprints match (the working tree key is the one that was pushed)
- the repository was ever public
- `SG_ENC_KEY` was in `.env` and `.env` was ever committed
- the tokens were issued with HS256 (symmetric) — then one key both signs and
  verifies, and a leak is total. `config.py` uses RS256 with a keypair, which
  is why an asymmetric leak is survivable.

Rotation itself is cheap here — unlike Tuya credentials, which need physical
device access: `python scripts/generate_keys.py` and restart. The only cost of
delaying is that sessions signed with the old key stop verifying.

## Removal from the remote is still worth doing

An unusable private key in a repository is still noise that invites a future
false alarm. It leaves when the branch is pushed from an account with write
access: `gh` is authenticated as DarkPushkin while the repo belongs to
PerfectFriend, so the push 403s. Confirm removal with
`git ls-tree -r <remote> | grep keys/` rather than assuming the push worked.
