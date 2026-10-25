# Release artifacts for several operating systems

Recipe for shipping one Flutter codebase as installable artifacts on Linux, Android, and
(where the toolchain allows) Windows/macOS, with the instructions that live next to the
code.

## What each target produces

| Target | Command | Artifact |
|---|---|---|
| Linux desktop | `flutter build linux --release` | `build/linux/x64/release/bundle/` — the whole directory is the deliverable, not just the binary |
| Android, one fat APK | `flutter build apk --release` | `build/app/outputs/flutter-apk/app-release.apk` |
| Android, per ABI | `flutter build apk --release --split-per-abi` | `app-arm64-v8a-release.apk` etc. — roughly a quarter of the fat APK each |
| Web | `flutter build web --release` | `build/web/` |

Windows and macOS desktop builds require their own host OS — they cannot be produced from
Linux. Say so up front rather than reporting a missing build as a failure of the code.

## Linux bundle: check the runtime, not just the build

A successful build says nothing about whether the bundle starts on a clean machine. The
bundle links against system GTK and secret-service libraries that are frequently absent on
minimal images:

```bash
for lib in libgtk-3-0 libsecret-1-0 libjsoncpp25 libstdc++6; do
  dpkg -s "$lib" >/dev/null 2>&1 && echo "$lib: ok" || echo "$lib: MISSING"
done
```

List these missing libraries in the release notes — they are the installer's dependency
list, and the user installs them.

## Smoke the bundle like a service

Start the built binary and prove it is alive, not merely that the file exists:

```bash
./build/linux/x64/release/bundle/<app> &
sleep 3
pgrep -af <app>                       # process alive
ss -ltnp | grep <port>                # its port is bound
```

A bound port proves the backend started. It does **not** prove the window rendered — see
the audit skill's "a listening port proves the service, not the interface" rule.

## Publish with the instructions inside the repo

A user who installs a side-loaded APK has no store listing, so the repository is the only
place the instructions can live. Keep them next to the code:

- `README.md` — what the app is, how to build it, how to install the artifact.
- Per-platform install steps, including the runtime dependencies above.
- Where the prebuilt artifacts are (a `releases/` directory or release assets), and the
  checksum of each, so a user can verify what they downloaded.

Commit the instructions in the same change as the build that they describe — instructions
that lag the binary are worse than none.

## Version discipline

Record the exact toolchain that produced the artifact (Flutter version, build mode) next
to the artifact. A debug build and a release build of the same commit are different
programs with the same version number.
