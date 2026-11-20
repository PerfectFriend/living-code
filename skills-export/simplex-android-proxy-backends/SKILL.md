---
name: simplex-android-proxy-backends
description: Use when adding proxy backends to SimpleX Android fork.
version: 1.0.0
author: Hermes Agent
license: MIT
category: software-development
tags: [simplex, android, proxy, xray, libv2ray, hermes-package]
related_skills: []
---

# Integrating hermes-package Proxy Backends into SimpleX Android Fork

## When to Use
Use this skill when adding real Xray/Shadowsocks/Tor/WireGuard proxy backends to the SimpleX Chat Android KMP fork (`apps/multiplatform/{android,common}/...`) using code from `~/Projects/SMPX/hermes-package`. Covers copying `libv2ray.aar`, wiring the Gradle dependency, writing `ProxyBackend`-conformant backends, rewriting `ProxyEngineImpl` to delegate to them, running Phase C verification, and attempting the Android build.

## Trigger
Integrating real Xray/Shadowsocks/Tor/WireGuard proxy backends into the SimpleX Chat Android fork (KMP `apps/multiplatform/{android,common}/...`) using code from `~/Projects/SMPX/hermes-package`.

## Procedure

### 1. Confirm repo structure
```bash
find apps/multiplatform -maxdepth 4 -type d | sort
```
Confirm `apps/multiplatform/android/src/androidMain/kotlin/` and `apps/multiplatform/common/src/commonMain/kotlin/` exist.

### 2. Copy libv2ray.aar and wire Gradle dependency (merge, not replace)
```bash
mkdir -p apps/multiplatform/android/libs
cp ~/Projects/SMPX/hermes-package/code/apps/multiplatform/android/libs/libv2ray.aar apps/multiplatform/android/libs/libv2ray.aar
```
Add `implementation(files("libs/libv2ray.aar"))` to `apps/multiplatform/android/build.gradle.kts` dependencies block only.

### 3. Add backend source files under repo's real package
The fork uses `chat.simplex.app.domain.proxy` (package uses `chat.simplex.common.domain.proxy`). Adapt all package declarations and imports. Create under `apps/multiplatform/common/src/androidMain/kotlin/chat/simplex/app/domain/proxy/backends/`:
- `ProxyBackend.kt` — `ProxyBackend` interface, `BackendHandle`, `PortAllocator` (ports 10801..10900)
- `XrayBackend.kt` — real Xray via reflection on `libv2ray.Libv2ray`/`CoreController`: `Seq.setContext` -> `initCoreEnv` -> `newCoreController` -> `startLoop(configJson, tunFd=0)`; fall back to `MissingLibv2rayBridge`
- `ShadowsocksBackend.kt` — SS via Xray outbound + `ss://` URI parser
- `TorBackend.kt` — torrc writer, `MissingTorBridge`
- `WireGuardBackend.kt` — `providesSocks5() = false`, honest refusal

### 4. Rewrite ProxyEngineImpl to delegate to real backends
Replace TODO stubs in `.../domain/proxy/ProxyEngineImpl.kt` with delegation to the four backends through `PortAllocator`. Keep `getHealthMetrics()` and SOCKS5 healthcheck.

### 5. Unblock `:common` Android compilation before building `:android:`
`:common:compileDebugKotlinAndroid` runs before `:android:` and fails first on pre-existing fork breakage — usually `expect`/`actual` keywords stripped from `commonMain`/`androidMain` pairs. Fix the gate before touching proxy code.

1. Find files where `expect`/`actual` were lost:
   ```bash
   git diff origin/stable -- apps/multiplatform/common/src/commonMain
   git diff origin/stable -- apps/multiplatform/common/src/androidMain
   ```
2. Restore `expect fun` in `commonMain/kotlin/chat/simplex/common/` and `actual fun` in `androidMain/kotlin/chat/simplex/common/` from `origin/stable`:
   ```bash
   git checkout origin/stable -- apps/multiplatform/common/src/commonMain/kotlin/chat/simplex/common/
   git checkout origin/stable -- apps/multiplatform/common/src/androidMain/kotlin/chat/simplex/common/
   ```
   **Do not touch `chat/simplex/app/` files** — they are fork-specific and may legitimately differ from upstream.
3. Verify `:common:compileDebugKotlinAndroid` passes before running `:android:`:
   ```bash
   ./gradlew :common:compileDebugKotlinAndroid --no-daemon
   ```

### 6. Run pre-build verification (Phase C)
```bash
bash ~/Projects/SMPX/hermes-package/scripts/verify_before_build.sh
```

### 7. Attempt the Android build
Set the env vars, then run the build in a DETACHED tmux session (foreground caps at ~420 s, `background=true` is SIGTERM'd at ~300 s with exit 143 and no incremental progress — tmux survives both):
```bash
export ANDROID_HOME=/home/thomas/build/android-sdk
export ANDROID_NDK_HOME=$ANDROID_HOME/ndk/27.3.13750724
export JAVA_HOME=/home/thomas/build/jdk/current
cd /home/thomas/simplex-fork-work/simplex-chat/apps/multiplatform
tmux new-session -d -s nexxbuild './gradlew :android:compileFossDebugKotlin :android:assembleFossDebug --offline --no-daemon > /tmp/build.log 2>&1; echo "GRADLE_EXIT=$?" >> /tmp/build.log'
sleep 280; grep -E "GRADLE_EXIT|BUILD" /tmp/build.log | tail -2
```

## Pitfalls

- **Package name mismatch:** hermes-package uses `chat.simplex.common.domain.proxy`; fork uses `chat.simplex.app.domain.proxy`. Adapt all package declarations and imports.
- **Pre-existing `:common` Android breakage:** `commonMain` has stubs without `androidMain` actuals (or `expect`/`actual` stripped). `:common:compileDebugKotlinAndroid` fails before `:android:` is reached — unrelated to proxy code; restore `expect`/`actual` from `origin/stable` for `chat/simplex/common/` first (step 5).
- **Do not touch `chat/simplex/app/` files during expect/actual restore** — fork-specific files may legitimately differ from upstream; restoring them from `origin/stable` would delete fork work.
- **Do not replace `build.gradle.kts` wholesale:** Merge only the dependency block into the existing KMP android file.
- **`override` cannot repeat default parameter values:** `override suspend fun healthCheck(addr: String = "localhost:5223", timeout: Int = 10)` fails — remove defaults from the override; they live on the interface declaration only.
- **Import paths are non-obvious — verify against the repo before guessing:** `TextAlign` → `androidx.compose.ui.text.style.TextAlign`; `RoundedCornerShape` → `androidx.compose.foundation.shape.RoundedCornerShape`; `verticalScroll` → `androidx.compose.foundation.verticalScroll` (not `.layout`); `MutableStateFlow`/`stateIn` → `kotlinx.coroutines.flow.*`; `SharingStarted` → `kotlinx.coroutines.flow.SharingStarted` (not `androidx.lifecycle`). Use `search_files` to confirm an existing repo file imports the symbol.
- **`Byte.toUnsignedInt()` may not resolve:** replace with `(byte.toInt() and 0xFF).toString(2)`.
- **`ByteArray.ifEmpty { }` does not exist:** replace `salt.ifEmpty { ByteArray(1) }` with `if (salt.isEmpty()) ByteArray(1) else salt`.
- **Flow.map type inference:** annotate the lambda parameter explicitly: `.map { entities: List<ProxyProfileEntity> -> ... }` when the compiler cannot infer it.
- **libv2ray.aar is ~60 MB:** Confirm packaging does not strip `.so` files.
- **CMake native library blocker for `assembleFossDebug`:** CMake link stage requires prebuilt `libsimplex.so` and `libsupport.so` in `common/src/commonMain/cpp/android/libs/<abi>/` (arm64-v8a, armeabi-v7a, x86_64, x86). Without them `:android:buildCMakeDebug[arm64-v8a] FAILED` with `ninja: error: ...libsimplex.so, missing and no known rule to make it`. Kotlin compilation (`:common:compileDebugKotlinAndroid`, `:android:compileFossDebugKotlin`) is unaffected — the blocker is only at link/package time. Do not treat this as a proxy-code failure. Fix: obtain prebuilt `.so` files from upstream SimpleX or hermes-package, or build them from upstream C++ sources.
- **No runtime test without device/emulator:** `adb devices` must show a device or running AVD before `curl -x socks5h://127.0.0.1:<port> https://ifconfig.co`.
- **Grep for every declaration of a class before patching it:** the fork duplicates some classes across `chat.simplex.app.domain...` and `chat.simplex.common.domain...` (e.g. two `PortAllocator` classes in the proxy backends packages). Patching only the copy one file imports leaves `unresolved reference` in files importing the other copy — `grep -rn "class PortAllocator" --include=*.kt common/src/androidMain` first, then patch all hits (or consolidate to one).
- **Long Gradle builds must run in tmux, not `background=true`:** background processes are killed at ~300 s (exit 143) mid-compile and Kotlin writes no incremental state on kill, so killed reruns never converge; a detached tmux session survives and the build finishes.

- **Screens added only under androidMain are unreachable until wired:** commonMain UI cannot import androidMain classes. Wire every new screen via an `expect` composable declared AND called in commonMain with androidMain/desktopMain `actual`s opening it through `ModalManager` (pattern in `android-kmp-apk-build`, section «Wiring androidMain-only screens»). A screen no menu/modal opens is dead code that still has to compile — keep `:common:compileDebugKotlinAndroid` green as the gate.
- **Consolidate duplicate proxy stacks on `chat.simplex.app.domain.proxy` (the Rust-backed one) and prove it:** repoint all app-side imports, then grep the app source tree for `import chat.simplex.common.domain.proxy` and require 0 hits — one leftover import silently binds a screen to the non-Rust engine.
- **Room access:** `AppDatabase.getDatabase` inside a `private companion object` is not callable outside that file. Remove `private` before building repositories/DAOs from screens or factories.
- **When `actual interface` members error with "Declaration must be marked with 'actual'"** (Kotlin 2.1.20): add `actual` to each member — do NOT blanket `git checkout origin/stable` over `commonMain`/`androidMain` source dirs to fix it, checkout reverts ALL local changes in those dirs including fork work.

## Verification
Success is `:common:compileDebugKotlinAndroid` compiling with 0 errors, then `:android:compileFossDebugKotlin` compiling, then a documented runtime attempt: `curl -x socks5h://127.0.0.1:<PORT> https://ifconfig.co` with full stdout/stderr captured.

## Report
Save as `ОТЧЁТ-NEMOTRON-HERMES.md` in `~/Projects/SMPX/` with the 10-section structure from `~/Projects/SMPX/ПОСЛАНИЕ-ДЛЯ-HERMES.md`.
