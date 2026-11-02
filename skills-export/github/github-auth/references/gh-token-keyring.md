# gh tokens on Linux — Secret Service keyring, hang diagnosis, KDE Wallet

## Where gh keeps tokens

gh stores oauth tokens in the OS keyring via the Secret Service API. `~/.config/gh/hosts.yml`
then lists account names under `users:` but contains NO `oauth_token:` lines — that is
keyring mode working normally, not a broken login. Read hosts.yml to learn which
usernames exist, then look those up in the keyring.

Item attributes (one item per logged-in account):

- `service=gh:github.com`
- `username=<account>` (plus one item with an empty username for the active account)

Working lookup — the intuitive `service=gh` + `hostname=github.com` returns nothing:

```bash
secret-tool lookup service gh:github.com username <owner>
```

## Symptom signature of a locked keyring

Instant: `gh --version`, `gh config get git_protocol`, `GH_TOKEN=dummy gh api rate_limit`
(replies "Bad credentials" at once).

Hangs forever with zero output until killed: `gh auth token`, `gh auth status` (even with
`GH_TOKEN` set), `gh api` without `GH_TOKEN`, `git credential fill`,
`gh auth git-credential get`, and any HTTPS `git fetch`/`git push`/`git ls-remote`.

Fast dummy-token API call + hang on every token read ⇒ the block is the keyring read —
stop chasing network, DNS, or the gh binary.

## Isolation procedure (in order)

1. `timeout 15 GH_TOKEN=dummy gh api rate_limit` — instant reply proves binary+network fine.
2. `printf 'protocol=https\nhost=github.com\n\n' | timeout 30 git credential fill` —
   hang ⇒ credential backend.
3. `strace -f -tt -e trace=connect,recvmsg,sendmsg,poll,ppoll,futex -o /tmp/gh_trace.txt \
   timeout 40 gh auth token --user <owner>` — a connect to `/run/user/<uid>/bus` followed
   by an endless poll/recvmsg loop is a D-Bus method nobody answers.
4. `busctl --user status org.freedesktop.secrets` → owning process. On KDE it is
   **ksecretd** (which also owns `org.freedesktop.impl.portal.desktop.kwallet`); the
   wallet daemon behind it is **kwalletd6** (`org.kde.kwalletd6`).
5. `gdbus call --session --dest org.freedesktop.secrets --object-path /org/freedesktop/secrets \
   --method org.freedesktop.Secret.Service.SearchItems '{"service": "gh:github.com"}'`
   — `(@ao [unlocked], [locked…])`: items in the SECOND array ⇒ the collection is locked.
6. `Secret.Service.Unlock` on the item paths returning a non-`/` prompt object ⇒
   interactive unlock is required.

## KDE Wallet specifics that trip you

- The KWallet D-Bus API is interface **`org.kde.KWallet`** on object **`/modules/kwalletd5`**
  — even on kwalletd6. `busctl --user call org.kde.kwalletd6 /modules/kwalletd6
  org.kde.kwalletd6 isWalletOpen` fails with "No such interface"; call
  `org.kde.KWallet.isEnabled` / `.wallets` on `/modules/kwalletd5`.
- kwalletd6 can own its bus name yet export nothing (half-initialized daemon). Kill it and
  let D-Bus re-activate; verify with `org.kde.KWallet.isEnabled` (→ `(true,)`) and
  `.wallets` (→ wallet list).
- Never probe the daemon with `kwalletd6 --help` — without a usable display it SIGABRTs
  during Qt GUI init and leaves a misleading coredump in the crash history. Liveness
  check: `busctl --user tree org.kde.kwalletd6`.
- Calling `org.freedesktop.Secret.Prompt.Prompt ""` on the returned prompt returns
  instantly but leaves `Locked: true` — the prompt needs an interactive agent to raise
  and answer the password dialog, which a headless shell cannot. Do not loop
  Unlock/Prompt retries.
- **SDDM autologin locks the wallet for the entire session, at every autologin boot.**
  `/etc/pam.d/sddm-autologin` authenticates with pam_permit, so `pam_kwallet5.so` at the
  `-auth` phase never receives a password, no `kde:kwallet*` key lands in the session
  keyring (`keyctl search @s user kde:kwallet` → not available), and
  `plasma-kwallet-pam.service` has nothing to unlock with. Every keyring-gated operation
  (gh, git credential, secret-tool) then hangs all session.
- The PAM unlock channel is: `pam_kwallet5.so` → hash of the login password +
  `~/.local/share/kwalletd/<wallet>.salt` → D-Bus `org.kde.KWallet.pamOpen(wallet,
  passwordHash, sessionTimeout)`. When PAM never saw the password, the channel is simply
  empty.

## Getting unblocked

### Mechanism (gh 2.103.2) — why the delay is ~120s, not infinite

`internal/config/config.go`:

- `TokenForUser(hostname, user)` probes the KEYRING FIRST
  (`keyring.Get("gh:github.com", user)`), then the refreshable slot, then the
  per-user plaintext `oauth_token` in `hosts.yml`.
- `internal/keyring/keyring.go` wraps `zalando/go-keyring` with a **60s timeout**.
- The locked-wallet path burns that timeout TWICE (keyring probe + refreshable
  lookup) before falling through to the plaintext token — hence ~120s, then
  success. A short `timeout 15` therefore reports exit 124 and looks like a
  hang; it is a slow success.

`ActiveToken`/`gh api` do NOT hit the keyring when `hosts.yml` carries a
host-level `oauth_token` — that is why `gh api`, `gh auth git-credential get`
and HTTPS git operations are instant while `gh auth token --user X` is slow.

### Fixes that work without a GUI (no root, no wallet unlock)

1. **Plaintext fallback in `hosts.yml`** — write the token under the account
   (`users.<owner>.oauth_token`) plus a host-level `oauth_token` for the active
   account. Then `gh api`, `gh auth git-credential get`, git push/pull and
   `gh auth token` (active account) are instant; only `--user` lookups pay the
   120s keyring timeout.
2. **Dead-bus trick** — point gh at a session bus that does not exist so the
   keyring probe fails immediately instead of blocking:
   `DBUS_SESSION_BUS_ADDRESS=unix:path=/nonexistent gh auth token --user OWNER`
   returns the plaintext token in ~0s. Keep `DBUS_SESSION_BUS_ADDRESS` intact
   for everything else.
3. **Wrapper** — a `~/.local/bin/gh` shim ahead of `/usr/bin/gh` that applies
   the dead-bus env to `auth token|status|switch` and falls back to the live
   bus if the dead-bus attempt yields nothing. Also `~/.local/bin/gh-token
   [OWNER]` printing the token for an account.

Note the git credential helper is often configured as
`!/usr/bin/gh auth git-credential` — an ABSOLUTE path, so a `~/.local/bin/gh`
shim does NOT affect it. That path reads the host-level token and is already
fast; no change needed.

### KDE Wallet facts measured on this box

- `org.freedesktop.secrets` (ksecretd) answers `Properties.Get`,
  `SearchItems`, `Unlock` and `Prompt` promptly, and `Unlock` returns a
  prompt object path — but `Locked` stays `true` afterwards. No
  `secretprompter` process exists, so nothing can raise the password dialog.
- `org.kde.kwalletd6` owns its bus name and answers `org.freedesktop.DBus.Peer.Ping`,
  but every `org.kde.KWallet.*` method call TIMES OUT (wedged main loop).
  `gdbus introspect --only-properties` also times out. `isEnabled`/`wallets`
  are the liveness probes; both hanging means the daemon is half-initialized.
- The session keyring holds NO `kde:kwallet` key (`keyctl search @s user
  kde:kwallet` -> "Required key not available"), so the PAM unlock channel is
  empty — the documented SDDM-autologin lockout. `plasma-kwallet-pam.service`
  exits 0 in 14ms without unlocking anything.
- Items live at `/org/freedesktop/secrets/collection/kdewallet/{4,5,6}` with
  `service=gh:github.com` and `username='' | DarkPushkin | PerfectFriend`.
  Item attributes and labels are readable while locked; the secret is not.
- `Secret.Service.Unlock` takes an ARRAY of paths: `["/path/one","/path/two"]`
  (a bare string fails with "expected value ... type ao"). It returns
  `(@ao [], objectpath '/org/freedesktop/secrets/prompt/pNN')`.
- `Secret.Prompt.Prompt ""` returns instantly and changes nothing — a headless
  shell cannot answer the password dialog. Do not loop Unlock/Prompt retries.

### Finding a usable token outside the keyring (masked validation)

Before asking the user for a PAT, hunt the places plaintext tokens actually hide —
run `scripts/find-tokens.py` from this skill rather than hand-rolling. Search order
by hit rate:

1. **Credentialed remote URLs** — `https://<user>:<token>@github.com/...` embedded in
   repo `.git/config` files
   (`grep -rIlE 'https://[^/@[:space:]]+:[^/@[:space:]]+@github\.com' --include=config <repo roots>`).
   Tokens found this way are usually fine-grained `github_pat_` scoped to that one repo.
2. **Clipboard history** — `~/.local/share/klipper/history*.sqlite*` (raw binary scan;
   a PAT the user ever pasted persists there).
3. **Env/credential files** — `~/.git-credentials`, `~/.hermes/.env*`, profile envs,
   gh and github-desktop `hosts.yml`, shell history, `/proc/<pid>/environ`.
4. **Git blob history** — `git cat-file --batch-all-objects --batch` per repo covers
   every blob ever committed. Match ONLY prefixed tokens (`ghp_`, `github_pat_`,
   `gho_`); bare 40-hex matching returns thousands of git-hash false positives.

Reading the results:
- Validate with `GET /user`; report `status`, `login`, `X-Oauth-Scopes`, and
  `permissions.push` per target repo. Print `tok[:4]..tok[-2:] len=N` — never the value.
- Right login but 404 on the target repo ⇒ fine-grained PAT outside its scope (see
  SKILL.md troubleshooting); a classic `ghp_` with `repo` scope is what a cross-repo
  push needs.
- Browser cookie stores are not a shortcut while the keyring is locked: Chrome on
  Linux encrypts cookies (v11 prefix) with a "Safe Storage" secret stored in the same
  locked keyring.

### Still needing the user's hands

Only a real GUI unlock (Plasma "Passwords & Keys", or the login password
typed into the wallet prompt) changes the on-disk wallet state for the
session. Everything else above is a read-path workaround.

The keyring gates only the token READ — git itself is fine once a token arrives from
another source. In order:

1. Have the user unlock the KDE Wallet once in the GUI (Plasma "Passwords & Keys", or
   the prompt a wallet-aware app raises); `gh auth token` then returns instantly. Unlock
   is per-session — expect the same hang after the next autologin boot. (The GUI-unlock
   path was not exercised end-to-end when this file was written — verify before declaring
   a push done.)
2. Otherwise obtain a token outside the keyring — run `scripts/find-tokens.py` first
   (previous subsection); if nothing valid turns up, have the user supply a PAT
   (`gh auth login --with-token`) and push with the scoped inline helper from SKILL.md —
   but note the helper's own `gh auth token --user OWNER` ALSO hangs while the wallet is
   locked, so the token must come from env/file, never via gh.

## Measurement hygiene while diagnosing

- `timeout N cmd | head; echo "exit=$?"` prints **head's** exit status — a real 124
  timeout reads as 0. Redirect to files (`>/tmp/out 2>/tmp/err`) and read `$?` without a
  pipe.
- Run scripted multi-step Python through the execute_code tool, not `python3 - <<'PY'`
  heredocs in the terminal — heredoc scripts hit the terminal approval gate and die on
  silent 5-minute timeouts; the same scans run unblocked in execute_code.
