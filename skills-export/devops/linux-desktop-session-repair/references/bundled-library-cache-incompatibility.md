# Bundled-library cache incompatibility (shared-cache corruption)

A recurring class of desktop failure: a component that **bundles its own newer
copy** of a shared library writes a cache in a format the **system** library
cannot read, through a path both of them share. The system library then reads
bytes it cannot parse and faults deep inside a call it never validates.

The general rule: **when two components disagree about a cache format, find
which one writes and which one reads, and block the writer.** Downgrading the
reader or deleting the offending data package treats the symptom.

## Signature

SIGSEGV with these frames, in **multiple unrelated Qt applications at once**:

```
FcCharSetHasChar
QFontEngineMultiFontConfig::shouldLoadFontEngineForCharacter
QFontEngineMulti::stringToCMap
QTextEngine::shapeText / QTextLine::layout_helper
```

Because the fault sits under text shaping, everything that draws text dies:
the desktop shell, a terminal, an editor. Seeing the same frames in a terminal
and in the shell is the confirmation — it is the shared layer, not either app.

## Tell

A font query answers self-inconsistently — the file it names does not declare
the family it was asked for, or a generic family resolves to a web font:

```bash
fc-match sans        # e.g. answered with a .woff whose family is "KaTeX_AMS"
fc-match monospace
```

Correct output names a real family for the file it returns, e.g. an ordinary
sans and an ordinary monospace face.

## Mechanism

1. The system library supports exactly one cache format version. Discover it:

   ```bash
   grep -ao '\.cache-[0-9]*' /usr/lib/x86_64-linux-gnu/libfontconfig.so.1* | sort -u
   ```

2. A bundled newer copy (Chrome, Electron, Chromium-based apps) writes a
   *different* version into the shared user cache, and for compatibility leaves
   symlinks named after the older versions pointing at the newer file:

   ```bash
   ls -la ~/.cache/fontconfig/
   # real  <hash>-le64.cache-12
   # links <hash>-le64.cache-9  -> <hash>-le64.cache-12   (likewise -10, -11)
   ```

3. The system library sees a plausibly-named file, follows the symlink, and
   parses a layout it does not understand. It fails later, at point of use,
   inside charset lookups — far from the cause.

**Diagnostic one-liner:** the highest `.cache-N` present in the user cache is
greater than the only `.cache-N` the system library supports. That gap is the bug.

## Fix

```bash
rm -rf ~/.cache/fontconfig
mkdir -p ~/.cache/fontconfig
fc-cache -f -r
```

Verify the probe is green before touching anything else:

```bash
fc-match sans
fc-match monospace
fc-match serif
fc-match "Noto Color Emoji"
```

Each must name a real family matching the file. A CJK probe is a good extra
signal that the fallback chain is intact:

```bash
fc-match "sans:charset=4e2d"
```

## The precise detector, and the forensics that beat guessing at the writer

**Detecting the corruption is exact and cheap — do it before theorising about
which app did it.** The fatal condition is *not* "a foreign version file
exists"; it is **an entry named after the SYSTEM version that is a symlink
into a foreign format**:

```bash
SYSV=$(strings -a /usr/lib/x86_64-linux-gnu/libfontconfig.so.1 | grep -oE '\.cache-[0-9]+' | grep -oE '[0-9]+' | sort -un | tail -1)
find ~/.cache/fontconfig -maxdepth 1 -type l -name "*-le64.cache-${SYSV}"   # any hit = broken
```

A benign case exists and must NOT be flagged: fontconfig 1.17+ writes its own
native version **as a real file** *and* a separate real compat file for the
older system (observed: real `cache-11` + real `cache-9`, no symlinks, fonts
resolve correctly). Only the symlink form is fatal. A "foreign version present"
check alone produces false positives.

**Forensics — read the format version out of the file header.** Byte at
**offset 4** of a `*-le64.cache-*` file *is* the CACHEVERSION it was written
with:

```bash
od -An -tu1 -j4 -N1 <file>     # 9 = system format, 11/12 = foreign
xxd -l 16 <file>               # same, visually
```

This names the writer's format class without guessing which app it was, and
it distinguishes a real file in a foreign format from a symlink.

**Observed on this machine (Ubuntu 26.04):**

| Copy | libfontconfig | Writes | Reaches the home cache? |
|---|---|---|---|
| System `/usr/bin/fc-cache` | 1.16.1 (Ubuntu 2.17.1) | `cache-9` | yes — the correct writer |
| flatpak 25.08 (Chrome, Chromium, firefox, librewolf, waterfox) | 1.16.0 upstream | `cache-12` + compat symlinks | **NO** — verified experimentally |
| flatpak 26.08 (Obsidian, ungoogled_chromium) | 1.17.0 | `cache-11` + real `cache-9`, and `cache-12` in its OWN dir | **NO** — verified experimentally |
| snap gnome-46-2404 / krita | 1.12.1 / 1.12.0 | `cache-9` / `cache-7` | no |

**Decide reachability from `filesystems=`, not from version.** A newer bundled
libfontconfig is necessary for the fault but not sufficient — the writer also
needs a path into the shared cache. For flatpak, that is a single decisive check:

```bash
grep -oE 'filesystems=[^;]*' /var/lib/flatpak/app/*/*/active/metadata | sort -u
# only entries with `home` in the list can reach ~/.cache at all
```

**Corrected conclusion — this supersedes an earlier wrong attribution in this
file.** A flatpak app writes to `~/.var/app/<id>/cache/fontconfig`, because
flatpak points `XDG_CACHE_HOME` there inside the sandbox. It therefore
**cannot** corrupt the home cache, and this was confirmed by experiment: killing
each app, deleting the home cache *and* the app's own cache, then relaunching
left the home cache empty for `com.google.Chrome`, `org.chromium.Chromium` and
`md.obsidian.Obsidian`.

Do **not** blame Chrome, Obsidian or Chromium merely because they bundle a
newer libfontconfig or were running at the moment of the write. That inference
was made here and it was wrong.

**Test a writer only by forcing a rebuild, and confirm the process died.** An
app whose own cache is still valid rewrites nothing, so "nothing appeared in the
home cache" proves nothing on its own. The test must (1) kill the candidate
completely, (2) delete the home cache, (3) delete the app's own cache,
(4) launch, (5) inspect. Two failure modes make a test vacuous while it still
looks like a clean pass:

- `flatpak run` against an already-running app just focuses the old process, so
  nothing rebuilds. Verify the kill succeeded before launching.
- A `pgrep -f`/`pkill -f` kill pattern matches the test script's own command
  line, so the script kills *itself*, silently skipping every later step. Use
  `flatpak ps` and `/proc/<pid>/exe` instead.

**Do not "confirm" a writer by running its binary outside the sandbox.** A
flatpak `fc-cache` invoked directly links the *host* libfontconfig and aborts
(`undefined symbol: FcConfigAcceptFilename` on the newer build; a bare
`SIGABRT` on the older one). It writes nothing, which is easy to misread as
"this version is safe" — the run never exercised the version under test. Bind
the runtime's own library and isolate `XDG_CACHE_HOME` if you must, and if it
still fails, **abandon the binary approach and read the format from the app's
own cache after launching it** — that data is trustworthy and cheap.

**The home-cache writer remains unidentified, and the fingerprint says it was
not a flatpak app.** The corrupt cache's 32 directory hashes match a plain host
`fc-cache` run **32/32** — the same font directory set the host scans. So the
writer used the host fontconfig *configuration* with a library that emits
format 12. Also relevant: `fontconfig` was reinstalled on this machine at
`2026-09-26 01:22` (`half-configured` → `installed` in `dpkg.log`), and the
corrupt cache was written on a later boot.

Note the ordering caveat on the reinstall theory: a package reinstall replaces
the *library*, so check whether the current system library still writes
`cache-9` before blaming the incident on that upgrade. If it does, the upgrade
is not the writer either, and the honest answer remains unidentified.

**Do not chase the writer past this point.** The damage class is fully
characterised, the detector is exact, and the repair is proven end to end. An
unidentified writer is not a blocker while the invariant "the home cache holds
only format 9 and nothing can write there" is enforced continuously. Spend the
remaining effort on enforcement, not on attribution.

**Enumerate, then empirically exclude — that closes the question without a
culprit.** Once the lock is armed, list everything that can still reach the
guarded path and launch each with the lock in place:

```bash
for m in /var/lib/flatpak/app/*/*/active/metadata; do
  grep -q 'filesystems=.*home' "$m" && echo "$m"
done                       # -> usually ONE app remains
chmod 555 ~/.cache/fontconfig
flatpak run <that.app>; sleep 30
stat -c '%a' ~/.cache/fontconfig; find ~/.cache/fontconfig -type l | wc -l
```

Lock held, file count unchanged, zero symlinks, no alert in the guard log =
the last candidate is exonerated by evidence. That is a stronger and more
useful answer to "will it break again?" than a confident attribution, and it
needs no root.

**`strings` is not a reliable writer test here.** Ubuntu's 1.16.1 reports
`cache-9` while the flatpak 25.08 build of the same soname writes `cache-12`.
Trust the header byte, or observe the app's own cache after launching it.

**`fc-match` naming `KaTeX_AMS-Regular.woff` for every family is the cheap
confirmation that state is corrupt.** `fonts-katex` is a legitimate package
and is never the cause.

## Reading the journal about an old boot

`journalctl --since ...` defaults to the **current** boot. An incident from
earlier today looks like it never happened unless you name the boot:

```bash
journalctl --list-boots --no-pager
journalctl -b -1 --since '2026-09-27 02:36:00' --until '2026-09-27 02:36:40' -o short-iso
```

This is what actually pinned the writer in the 2026-09-27 investigation: the
default-boot query returned empty and nearly led to a wrong conclusion.

## Make it stick

The bundled app rewrites the cache on next launch, and the fault returns.

**Enforce the lock on EVERY run, not only after a repair.** This is the single
most important lesson from the recurrence. The first fix purged the cache and
left the directory writable; the next app launch re-corrupted it. A guard that
locks only inside its repair branch has a silent hole: anything that resets the
mode — an installer, a cleanup script, a test that `chmod 755`s the directory —
leaves you unprotected with no error anywhere. The healthy path must re-assert
the lock too:

```bash
if check; then
  cur=$(stat -c '%a' "$CACHE")
  [ "$cur" != 555 ] && chmod 555 "$CACHE" && log "lock restored ($cur -> 555)"
  exit 0
fi
```

Verify that branch specifically. It runs 99% of the time and a repair-only test
never exercises it, which is exactly how the original hole survived a "fix" that
was reported as working.

**On a relapse, check whether the guard was actually armed last time — do not
assume it was.** If the user cache contains `.cache-12` files and the directory
is mode `755`, the previous session purged but never locked, so the return is
expected rather than mysterious:

```bash
ls -ld ~/.cache/fontconfig
ls ~/.cache/fontconfig/ | grep -o 'cache-[0-9]*' | sort -u
# 755 + cache-12  -> guard was never armed; re-purge, then chmod 555
```

**Naming the writer (concrete case).** Bundled copies live in snaps
(`find /snap -name 'libfontconfig.so.1.*'`), in flatpak runtimes
(`/var/lib/flatpak/runtime/*/*/files/lib/...`), and occasionally in an SDK tree
(`~/build/android-sdk/emulator/lib64/qt/lib/`). Report the paths found, but
remember that *possessing* a newer copy is not *writing* to the home cache —
see the correction above. Prefer the read-only lock over asking the user to
purge snap or flatpak content: the lock needs no root and survives every
relaunch.

**On "just update the app" as a fix — check before recommending it.** Two
different questions, and they have different answers:

1. *Would updating fix it?* Usually not. On this machine
   `flatpak update --app com.google.Chrome` reports "Нечего выполнять": the
   installed build is already current, and it is the *runtime*
   (`org.freedesktop.Platform/25.08`) that carries the newer libfontconfig, not
   the app version. Updating the app cannot move the runtime.
2. *Would reinstalling from another source help?* Also no, and it is worth
   answering because users ask. Check the available version and the runtime the
   app is actually pinned to:

   ```bash
   flatpak remote-info flathub <app-id> | sed -n 's/^ *\(Версия\|Загрузить\): *//p'
   flatpak info --system <app-id> | grep -E '^runtime='   # from the metadata file
   ```

   If the installed version already equals the remote one, there is nothing
   newer to fetch, and reinstalling deletes a working install to obtain the same
   build. If the app is already on the newer runtime, the faultful library is
   not in its closure at all.

State the check and its result in one line. It takes ten seconds and it stops a
destructive reinstall being carried out on the strength of a guess.

**Do not purge the font package.** `fonts-katex` legitimately owns
`KaTeX_AMS-Regular.ttf`. A bad `fc-match` naming it means the corrupt cache
pointed there, not that the package is wrong; removing it treats the symptom and
costs the user real math fonts.

**Lock the cache read-only** — valid only when the user keeps no personal font
directories, because then the user cache serves no purpose:

```bash
ls -d ~/.fonts ~/.local/share/fonts ~/.fontconfig   # all absent -> safe to lock
chmod 555 ~/.cache/fontconfig
```

Then verify both halves:

```bash
touch ~/.cache/fontconfig/probe   # must be denied
fc-match sans                     # must still resolve correctly
```

If the user *does* keep personal fonts, do not lock the directory — narrow the
bundled app's cache location instead, or accept the periodic rebuild.

## Pruning duplicate applications safely

Once the corruption class is understood, users often want unrelated duplicates
of the same app gone (several Chrome/Chromium builds installed side by side).
This is ordinary package management, not desktop repair, but two rules from the
repair work carry straight over:

- **Identify what is running by executable path, not by name.** Every
  Electron/Chromium app ships `chrome` and `chrome_crashpad_handler`; an agent
  desktop app matched those and looked exactly like a browser. `/proc/<pid>/exe`
  settles it, and the agent's own helper is easy to destroy by accident.
- **Separate the application from its data before removing anything.** Profiles
  and logins live outside the package, and users are explicit about keeping them
  when they are (`~/.var/app/<id>/` for flatpak, `~/.config/<name>/` for a
  native install). Decide with the user what is kept, then say in the summary
  exactly which profile survived.

Check the installation scope before writing removal commands — a package in the
system install (`/var/lib/flatpak`, `/opt`) needs root, while a user-scoped one
does not, and `flatpak info` without `--system` silently reports "not installed"
for a system package, which makes a working script skip every target:

```bash
flatpak info --system <app-id>     # --system matters for scope
```

Prefer `pkexec` over `sudo` for the root step so the credential prompt lands on
the user's screen. Verify afterwards with an independent probe: package gone,
`/opt` path gone, the kept profile still present, and the retained app still
listed as running.

## Optional, and usually unnecessary

Purge the data font package that made the mismatch visible. It removes the
trigger and the risk together, but requires root and the user's password — offer
it, do not push for it, and finish the user-level fix first either way.

## Scope note

Nothing here is specific to fonts. The same shape appears whenever a
self-contained app ships a newer copy of a library and shares a cache directory
with the distro's copy: find the format gap, then block the writer.
