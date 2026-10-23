# Backing up authenticated browser profiles (and proving the backup works)

Users with many accounts cannot afford to re-authenticate after a profile loss.
Copying the profile directory is necessary but **not sufficient** — the session
secrets are encrypted with a key that usually lives outside the profile.

## What each format needs, and what is unrecoverable without it

| Format | Profile path | Session key | Non-regenerable file |
|---|---|---|---|
| Firefox (snap) | `~/snap/firefox/common/.mozilla/firefox/<id>` | none — `key4.db` in profile | `key4.db` |
| Chrome (flatpak) | `~/.var/app/<id>/config/<vendor>/<product>` | `v10` AES key in kwallet | the kwallet entry |
| Chrome (native) | `~/.config/<vendor>/<product>` | same | same |
| Chromium (snap) | `~/snap/chromium/common/<name>` | same, Chromium key | same |

`key4.db` inside the profile makes a Firefox backup self-contained. Chrome's key
does **not** live in the profile — back up the keyring file too, and say plainly
which of the two guarantees you have.

## Backup procedure

```bash
STAMP=$(date +%Y%m%d-%H%M%S)
DEST=~/.cache/browser-backup-$STAMP
mkdir -p "$DEST"

cp -a ~/snap/firefox/common/.mozilla/firefox/<id>       "$DEST/firefox-<id>"
cp -a ~/.var/app/<appid>/config                          "$DEST/chrome-config"
cp -a ~/snap/chromium/common/agent-profile               "$DEST/chromium-agent-profile"

# the keyring — without it the Chrome/Chromium halves are inert
for f in ~/.local/share/kwalletd/kdewallet.kwl \
         ~/.local/share/kwalletd6/kdewallet.kwl \
         ~/.local/share/keyrings/login.keyring; do
  [ -f "$f" ] && cp -a "$f" "$DEST/" && echo "saved: $f"
done
```

Always write a `RESTORE.md` next to it with the exact restore commands and the
profile paths. A backup nobody can apply under pressure is not a backup.

**Pitfall — `cp -a` to a non-ext4 target returns nonzero while the data is
fine.** Copying browser profiles to a USB/FAT/exFAT disk fails on symlinks the
profile contains (`SingletonLock`, `SingletonSocket`, `SingletonCookie`) with
`Operation not permitted`, and `cp` reports failure. Those are runtime lock
files, not data. **Verify by content, not by exit code:**

```bash
D=<dest>
for f in firefox-<id>/cookies.sqlite firefox-<id>/key4.db \
         chrome-config/Default/Cookies "chrome-config/Local State" \
         kdewallet.kwl RESTORE.md; do
  [ -f "$D/$f" ] && echo "OK $f" || echo "MISSING $f"
done
# then count rows, which proves the DBs survived the copy
sqlite3 "file:$D/firefox-<id>/cookies.sqlite?immutable=1" 'select count(*) from moz_cookies'
```

A destination larger than the source is expected here and is not corruption.

## Proving a backup is usable

A copied directory proves nothing about whether the sessions still decrypt.
Decode the cookie format and decrypt one value from the **backup copy**:

```
v10/v11 prefix → strip 3 bytes → AES-256-CBC
key = PBKDF2(secret, b"saltysalt", dkLen=16, count=1)
iv  = b"\x00" * 16
```

A decrypted value that is printable ASCII is the proof. Non-printable garbage
means the key does not match — the profile is intact but the sessions will not
come back.

```python
import base64, sqlite3
from Crypto.Cipher import AES
from Crypto.Protocol.KDF import PBKDF2

pwd = base64.b64decode(SECRET)          # or SECRET.encode() if raw
key = PBKDF2(pwd, b"saltysalt", dkLen=16, count=1)
con = sqlite3.connect(f"file:{DB}?immutable=1", uri=True)
for host, name, val in con.execute(
        "select host_key,name,encrypted_value from cookies "
        "where length(encrypted_value)>3"):
    blob = bytes(val[3:])
    blob = blob[:len(blob) - len(blob) % 16]
    dec = AES.new(key, AES.MODE_CBC, iv=b"\x00"*16).decrypt(blob)
    if all(32 <= c < 127 for c in dec[:24]):
        print("OK", host, name, dec[:32])
```

Install the crypto in a throwaway venv (`uv venv` + `uv pip install pycryptodome`);
do not touch the system interpreter.

## Where the Chrome key lives

Folder `Chrome Keys`, entry `Chrome Safe Storage`; when `Local State` contains
`os_crypt.portal` the key is filed under `xdg-desktop-portal/<app-id>` instead.
Enumerate what the wallet claims to hold before assuming the key is absent:

```bash
python3 -c "import json;d=json.load(open('~/.local/share/kwalletd/kdewallet_attributes.json'));[print(k) for k in d]"
```

**Pitfall — a kwallet handle does not survive the client call that opened it.**
`open()` returns a handle bound to the calling process; a later `qdbus6` from a
different process gets `isOpen(handle) == false` and `readPassword` returns an
**empty string with no error**. So an empty read proves nothing about whether
the key exists. Open and read inside one process, retrying while the user
authenticates. If that path yields nothing, check whether a secret-service
provider is even running (`gnome-keyring-daemon`, `secret-tool`); `libsecret`
alone is not a keyring, and with no provider the round trip is broken by design.

## Reporting rule

State per format whether restoration is **proven** (decrypted a value), **safe**
(the key material is in the backup and the platform is unchanged), or
**unverified** (files copied, decryption not demonstrated). Never collapse
"unverified" into "done" — for a user with dozens of accounts the difference
decides whether a bad day costs a minute or an afternoon. If Chrome is
unverifiable, say so and offer the cheap mitigation: re-authenticate the few
highest-value services in the live profile once, so they are captured as a
working session in every future backup.
