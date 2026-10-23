# Flatpak splits Firefox data — after a crash it can open an empty profile

**Symptom.** The user reports that "everything I was logged into is gone" and
many sites need re-authentication. Nothing was actually deleted.

**Cause.** Two things combine:

1. Flatpak splits a single app's data across `config/` and `cache/`
   (`~/.var/app/<id>/config/...` and `~/.var/app/<id>/cache/...`). A Firefox
   installed by BOTH snap and flatpak therefore has several unrelated profile
   trees, and only one of them is the user's real one.
2. When a profile directory is missing, Firefox creates a fresh empty one and
   writes `Default=1` for it in `profiles.ini`. If an older profile already had
   `Default=` under an `[Install...]` section, **two profiles claim to be
   default** and Firefox opens the empty one.

**Why a crash triggers it.** The same corrupted post-crash state that breaks
fonts leaves Firefox re-creating its profile tree. Check the profile's
creation time against the crash window before assuming data loss.

**Triage — which profile is the real one:**

    # all profile trees
    find /home/thomas -maxdepth 8 -type d -name firefox -path '*.mozilla*'
    # every places.sqlite / logins.json on the box
    find /home/thomas -maxdepth 7 \( -name places.sqlite -o -name logins.json \)

Score each candidate profile by size and by presence of `cookies.sqlite`,
`logins.json` and `key4.db`. `key4.db` is the one that cannot be regenerated:
without it saved passwords cannot be decrypted. A profile holding a single
`times.json` and no databases is an empty auto-created shell — safe to drop.

    # what is actually inside a profile
    du -sh "$PROFILE"; ls -A "$PROFILE"

**Fix.** Back up first, always — 158M is cheap next to re-authenticating:

    cp -a "$PROFILE" "$BACKUP_DIR"

Then remove the `Default=1` conflict so the correct profile wins:

    [Profile0]
    Name=default-release
    IsRelative=1
    Path=jqzuvpij.default-release
    Default=1

    [InstallCF146F38BCAB2D21]
    Default=jqzuvpij.default-release
    Locked=1

Launch explicitly while the user confirms, so the right profile is guaranteed
rather than merely probable:

    /snap/bin/firefox --profile /home/thomas/snap/firefox/common/.mozilla/firefox/wdvfi9hx.default

**Verify it actually took the profile** — a running process is not proof:

    # 1. the process was started with the profile you intended
    tr '\0' '\n' < /proc/<pid>/cmdline | grep -A1 profile
    # 2. the profile's DB is being written to RIGHT NOW
    stat -c '%y' "$PROFILE/cookies.sqlite"   # must be ~now, not months old
    # 3. session count is intact
    python3 -c "import sqlite3;c=sqlite3.connect('file:$PROFILE/cookies.sqlite?immutable=1',uri=True);print(c.execute('select count(*) from moz_cookies').fetchone()[0])"

Open `-immutable=1` URIs: the browser holds the DB, and a normal connect would
either block or need a copy.

**Lessons**

- Never delete a suspect profile before counting its databases. Rename with a
  timestamp suffix instead — recoverable, still stops Firefox opening it.
- When the user says data vanished after a crash, check timestamps before
  offering sympathy or reinstall advice; the data is usually intact.
- Keep `key4.db` in any backup of a browser profile, or the backup is useless
  for passwords.

## Collapsing duplicate installers (the recurring follow-up)

Once the right copy is identified and restored, the user usually wants the
others gone so the mistake cannot recur. Removing a browser is not symmetric
across packaging formats, and the damage lands in different places:

| Format | Package | Per-user data |
|---|---|---|
| snap | `snap remove <name>` | `~/snap/<name>/common/...` |
| flatpak | `flatpak uninstall <id>` | `~/.var/app/<id>/` (often 300M+) |
| native | `apt purge <pkg>` | `~/.config/<vendor>/<product>/` |

Two rules that decide the order:

1. **The package and its data are separate.** After `uninstall`, the per-user
   tree survives in full and is easy to forget. Tell the user the disk is not
   reclaimed until the second step, and offer it explicitly:

   ```bash
   flatpak uninstall -y <id>          # package
   du -sh ~/.var/app/<id>            # still there
   cp -a ~/.var/app/<id> "$BACKUP"   # back up BEFORE this
   rm -rf ~/.var/app/<id>            # data reclaimed
   ```

2. **A duplicate copy can hold sessions the surviving one lacks.** Diff the
   profile stores before removing, and surface the delta instead of assuming
   overlap:

   ```python
   # cookie hosts per profile
   import sqlite3
   def hosts(p):
       c = sqlite3.connect(f'file:{p}/cookies.sqlite?immutable=1', uri=True)
       return {r[0]: r[1] for r in
               c.execute('select host,count(*) from moz_cookies group by host')}
   only = [h for h in hosts(doomed) if h not in hosts(keeper)]
   ```

   Cookies cannot be imported from a foreign profile file by Firefox, so those
   services must be re-authenticated by hand. Quantify them (count per host)
   and let the user choose: accept the re-login, migrate first, or just
   suppress the extra launcher entry.

**Pitfall — a per-app failure log is not evidence of a real session.** Orphaned
trees kept `Cookies` and `History` files of a few kilobytes. Size is the tell:
a real profile carries a multi-megabyte `places.sqlite`. Confirm before
discarding, and keep the copy in a backup dir rather than deleting outright.

**Pitfall — one entry per package is still ambiguous after removal.** Both snap
and flatpak Firefox ship a `firefox.desktop`, so the menu keeps two identical
entries and the user can re-trigger the original bug by picking the wrong one.
Count launcher files to confirm the collapse actually happened:

    ls /var/lib/snapd/desktop/applications/ /usr/share/applications/ \
       ~/.local/share/applications/ /var/lib/flatpak/exports/share/applications/ \
       | grep -ci firefox     # want 1
