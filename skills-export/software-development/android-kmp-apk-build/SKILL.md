---
name: android-kmp-apk-build
description: "Build Android KMP APKs with proxy backends."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [android, kotlin, multiplatform, gradle, apk, proxy]
---

## When to Use

Задача требует собрать Kotlin Multiplatform Android APK из форка simplex-chat
с прокси-бэкендами (Xray/libv2ray, Shadowsocks, Tor, WireGuard) и разрешить
KMP expect/actual конфликты между commonMain и androidMain.

Триггер: запрос на сборку APK для Android из simplex-fork-work репозитория,
добавление прокси-бэкендов, изменение applicationId или названия приложения.

---

# Android KMP APK Build — simplex-chat fork (NeXX)

Use when building a Kotlin Multiplatform Android APK from the simplex-chat fork at `/home/thomas/simplex-fork-work/simplex-chat/apps/multiplatform`, including adding proxy backends (Xray/libv2ray, Shadowsocks, Tor, WireGuard) and resolving KMP expect/actual platform declarations.

## Procedure

1. **Set environment** before every Gradle call:
   ```bash
   export ANDROID_HOME=/home/thomas/build/android-sdk
   export ANDROID_NDK_HOME=$ANDROID_HOME/ndk/27.3.13750724
   export JAVA_HOME=/home/thomas/build/jdk/current
   export PATH=$JAVA_HOME/bin:$ANDROID_HOME/cmdline-tools/latest/bin:$ANDROID_HOME/platform-tools:$PATH
   ```

2. **Add libv2ray.aar dependency** in `android/build.gradle.kts`:
   ```kotlin
   implementation(files("libs/libv2ray.aar"))
   ```
   Copy the AAR to `android/libs/` before sync.

3. **Add proxy backend files** under `common/src/androidMain/kotlin/chat/simplex/app/domain/proxy/backends/`:
   - `ProxyBackend.kt` — `ProxyBackend` interface, `BackendHandle`, `PortAllocator`
   - `XrayBackend.kt` — delegates to `libv2ray.Libv2ray` via reflection (`Class.forName("libv2ray.Libv2ray")`)
   - `ShadowsocksBackend.kt` — SS via Xray outbound (same AAR), SIP002 `ss://` parser
   - `TorBackend.kt` — torrc writer, `MissingTorBridge`; bridges NOT hardcoded
   - `WireGuardBackend.kt` — `providesSocks5() = false`, honest refusal

4. **Rewrite `ProxyEngineImpl.kt`** to delegate `start()`/`stop()` to real `ProxyBackend` instances via `PortAllocator` instead of TODO stubs.

5. **Restore `expect`/`actual` correctly** — `git checkout origin/stable` on `commonMain/` and `androidMain/` restores the correct keywords. Do NOT add `actual`/`expect` via regex to all top-level `val`/`var`/`fun` — only platform declarations that have counterparts in the other source set need them.

6. **Fix Kotlin compilation errors** in this order:
   - Remove default parameter values from `override` functions — Kotlin forbids them
   - `TextAlign` → import from `androidx.compose.ui.text.style.TextAlign`, not `androidx.compose.ui.text.TextAlign`
   - `SharingStarted` → import from `kotlinx.coroutines.flow.SharingStarted`, not `androidx.lifecycle.SharingStarted`
   - `stateIn`/`MutableStateFlow` → import from `kotlinx.coroutines.flow`, not `kotlinx.coroutines`
   - Explicit type annotation on lambdas when type inference fails (`entities: List<ProxyProfileEntity>`)
   - Replace `byte.toUnsignedInt()` with `(byte.toInt() and 0xFF).toString(2).padStart(8, '0')`
   - Replace `salt.ifEmpty { ... }` with `if (salt.isEmpty()) ... else ...`

7. **Provide native .so files** — `libsimplex.so` and `libsupport.so` must exist in `common/src/commonMain/cpp/android/libs/<abi>/` for each ABI (arm64-v8a, armeabi-v7a). Extract from official SimpleX APK release if not built from source.

8. **Build:**
   ```bash
   ./gradlew :common:compileDebugKotlinAndroid
   ./gradlew :android:compileFossDebugKotlin
   ./gradlew :android:assembleFossDebug --no-daemon
   ```
   Verify `GRADLE_EXIT=0`. Kotlin compilation succeeds independently of `assembleFossDebug`.

9. **Application ID & app name** — set `applicationId = chat.nexx.app` in `android/build.gradle.kts` to avoid conflicts with installed SimpleX (`chat.simplex.app`). Set `app_name = NeXX` in `values/strings.xml` and `values-ru/strings.xml`.

## Pitfalls

- `git checkout origin/stable -- apps/multiplatform/common/src/androidMain/` reverts ALL local changes including untracked new files (backend files, ProxyEngineImpl). Recreate them after checkout if needed.
- Adding `actual`/`expect` via broad regex to every `val`/`var`/`fun` breaks declarations that exist on only one platform side — restore from `origin/stable` instead.
- `override suspend fun healthCheck(...)` cannot have default parameter values — remove them.
- `TextAlign.Center` resolves only via `androidx.compose.ui.text.style.TextAlign`.
- `SharingStarted.Lazily` resolves only via `kotlinx.coroutines.flow.SharingStarted`.
- `assembleFossDebug` fails if `libsimplex.so`/`libsupport.so` are missing from `cpp/android/libs/<abi>/` — CMake requires them.
- armeabi-v7a APK does not install on x86_64 emulator (`INSTALL_FAILED_NO_MATCHING_ABIS`); SimpleX does not ship x86_64 `.so`.
- Credentials/keys must not be stored — replace with `[REDACTED]` in logs and context.

## User preferences

- Reports and all output in Russian.
- `applicationId = chat.nexx.app`, app name `NeXX`.
- WireGuard is L3 tunnel, not SOCKS5 — honest refusal in code.
- Tor bridges fetched at runtime from bridges.torproject.org, never hardcoded.
- Shadowsocks prefers Xray/libv2ray outbound reuse, not separate ss-local.
- Backend package: `chat.simplex.app.domain.proxy.backends` (adapted from hermes-package's `chat.simplex.common.domain.proxy.backends`).

## Output paths

- APK: `apps/multiplatform/android/build/outputs/apk/foss/debug/android-foss-arm64-v8a-debug.apk` and `android-foss-armeabi-v7a-debug.apk`
- Build log: `/tmp/build_nexx_*.log`
