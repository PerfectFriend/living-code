# Packaging: AppImage (Linux) + Android APK — NeXXus-Node

Recipes proven on this host (Linux, ~/build toolchain). CI mirrors them in `.github/workflows/ci-release.yml` (jobs `appimage`, `android`).

## AppImage

```bash
# deps: appimagetool (auto-downloaded to dist/ on first run), or pass as 4th arg
bash scripts/build-appimage.sh "$CARGO_TARGET_DIR_NEXXUS/release/nexxusd" \
  "$CARGO_TARGET_DIR_NEXXUS/release/nexxus-desktop" 2.0.0
# FUSE-less host/CI: APPIMAGE_EXTRACT_AND_RUN=1 bash scripts/build-appimage.sh ...
# output: dist/NeXXus-<version>-x86_64.AppImage (~11 MB)
# verify: chmod +x dist/*.AppImage && ./dist/*.AppImage --appimage-extract && \
#   test -x squashfs-root/usr/bin/nexxusd && rm -rf squashfs-root
```

AppDir layout: `usr/bin/{nexxusd,nexxus-desktop}`, `nexxus.desktop` (+ copy in `usr/share/applications`), icon `nexxus.png` (from `nexxus-desktop/src-tauri/icons/icon-256.png`) + `usr/share/icons/hicolor/256x256/apps/nexxus.png`, `AppRun` (exec nexxus-desktop), AppStream metainfo.

AppStream rules that cost time if missed:
- component `id` must be reverse-DNS (`io.github.perfectfriend.nexxus`) AND the file name must equal `<id>.appdata.xml` — a bare `nexxus.appdata.xml` fails appstreamcli with `cid-desktopapp-is-not-rdns` + `metainfo-filename-cid-mismatch`.
- add `url type="homepage"` and a `developer` block or validation warns/fails.
- always run `appstreamcli validate packaging/<id>.appdata.xml` before packaging; appimagetool runs it too and aborts on failure.

## Android APK — nexxus-mobile/ (NeXXus Node Mobile)

Minimal WebView app; NO Kotlin plugin (AGP 9 + kotlin-android double-registers the `kotlin` extension → apply only `com.android.application`, write MainActivity in Java).

- `nexxus-mobile/app/build.gradle.kts`: AGP 9.1.1, `namespace "io.github.perfectfriend.nexxus.mobile"`, compileSdk 36, minSdk 24, deps `androidx.appcompat:appcompat:1.7.0` + `androidx.webkit:webkit:1.12.1` (both in the shared gradle cache).
- Manifest: `INTERNET` + `usesCleartextTraffic="true"` (ws:// to LAN node; onion via Orbot socks).
- UI: `app/src/main/assets/www/index.html` + `app.js` — WS JSON-RPC client (auth → one method per connection), buttons for node_status/peers/chunks/smp + SMP send form.
- `local.properties`: `sdk.dir=/home/thomas/build/android-sdk`.

Build (long — detached tmux, NOT foreground/background terminal):
```bash
export ANDROID_HOME=/home/thomas/build/android-sdk JAVA_HOME=/home/thomas/build/jdk/temurin-21 \
  GRADLE_USER_HOME=/home/thomas/build/gradle PATH=$JAVA_HOME/bin:/home/thomas/build/bin:$ANDROID_HOME/cmdline-tools/latest/bin:$ANDROID_HOME/platform-tools:$PATH
cd nexxus-mobile
tmux new-session -d -s nexxmobile 'gradle :app:assembleDebug --no-daemon --max-workers=4 > /tmp/nexxmobile-build.log 2>&1; echo "GRADLE_EXIT=$?" >> /tmp/nexxmobile-build.log'
# poll: grep GRADLE_EXIT /tmp/nexxmobile-build.log   (0 = ok)
```
Wrapper: `gradle wrapper --gradle-version 9.8.2` once so CI can use `./gradlew`.

Verify + export:
```bash
aapt dump badging app/build/outputs/apk/debug/app-debug.apk   # package, uses-permission, launchable-activity
unzip -l app-debug.apk | grep assets/www                     # UI inside
mkdir -p ~/apkexport && cp app-debug.apk ~/apkexport/NeXXus-Mobile-universal-debug.apk
```

## Windows

- CI job `windows` in `.github/workflows/ci-release.yml` cross-compiles the DAEMON: target `x86_64-pc-windows-gnu` (mingw-w64), uploads `nexxusd.exe` as a release artifact and runs a PE-header smoke on it. The desktop monitor on Windows still needs a real Windows host (WebView2).
- Still UNBUILT — do not report as done: the MSI/InnoSetup installer and the WinSW service wrapper (`scripts/build-windows-pkg.sh` is only an entry-point stub). Full Windows release packaging is blocked on a Windows build target.
