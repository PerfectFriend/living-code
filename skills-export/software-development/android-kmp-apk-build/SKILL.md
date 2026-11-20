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
   - `Alignment.CenterVertically` → `import androidx.compose.ui.Alignment` (NOT from material3)
   - `clickable` → import via alias `import androidx.compose.foundation.clickable as composeClickable` to avoid material/material3 conflict
   - `KeyboardOptions(numeric = true)` does not exist — remove `numeric = true`
   - `collectAsState()` on `StateFlow<T>` returns `T` — do NOT call `.value` on the unwrapped result
   - Two `ProxyProvider`/`ProxyHealthStats` types exist — `chat.simplex.app.domain.proxy` AND `chat.simplex.common.domain.proxy`; import both from the `app` package consistently
   - `actual interface ProxyEngine` in androidMain when commonMain declares `expect interface ProxyEngine` — in Kotlin 2.1.20 EACH MEMBER of the actual interface must also carry `actual`, otherwise the compiler errors on every unmarked member
   - Remove orphaned `expect`/`actual` declarations that exist on only one platform side (e.g. standalone `Flow.map` extension in androidMain)

7. **Add NetworkSettingsScreen UI** — full-screen composable for configuring proxy backends:
   - `NetworkSettingsScreen.kt` (609 lines) with `NetworkSettingsViewModel` — models `NetworkServer`/`NetworkSettings`/`NetworkTestResult`/`NetworkServerType` (Xray/Shadowsocks/Tor/WireGuard/Relay)
   - Supports `.onion` addresses, Tor relays, Tor-only mode, blocking non-Tor servers, DNS over Tor, leak protection, connection testing
   - Embed in `ProxySettingsScreen.kt` via `showNetworkSettings` boolean state; add "Network Settings" button
   - `ProxyEngine` passed as constructor parameter to ViewModel — NO `Context` dependency
   - Use emoji instead of `Icons.Default` to avoid material/material3 import conflict
   - Add `@OptIn(ExperimentalMaterial3Api::class)` where needed

8. **Provide native .so files** — `libsimplex.so` and `libsupport.so` must exist in `common/src/commonMain/cpp/android/libs/<abi>/` for each ABI (arm64-v8a, armeabi-v7a). Extract from official SimpleX APK release if not built from source.

9. **Build (offline, enough heap, survive Hermes timeouts):**
   ```bash
   export ANDROID_HOME=/home/thomas/build/android-sdk
   export ANDROID_NDK_HOME=$ANDROID_HOME/ndk/27.3.13750724
   export JAVA_HOME=/home/thomas/build/jdk/current
   export PATH=$JAVA_HOME/bin:$ANDROID_HOME/cmdline-tools/latest/bin:$ANDROID_HOME/platform-tools:$PATH
   export GRADLE_OPTS="-Xmx4g -XX:MaxMetaspaceSize=1g"  # fork's gradle.properties has only -Xmx2048m — OOMs :android:compileFossDebugKotlin after :common changes
   cd /home/thomas/simplex-fork-work/simplex-chat/apps/multiplatform
   ./gradlew :android:compileFossDebugKotlin :android:assembleFossDebug --no-daemon --offline --max-workers=1
   ```
   - Gradle cache lives at `/home/thomas/build/gradle/caches/modules-2/files-2.1` (GRADLE_USER_HOME=/home/thomas/build/gradle); builds here run `--offline` — only cached artifacts resolve.
   - Run Gradle via a DETACHED tmux session, then poll with SHORT foreground commands: a foreground call that hits the ~420 s cap SIGTERMs its whole process group, and a `terminal(background=true)` process is SIGTERM'd at ~300 s (`GRADLE_EXIT=143`) — the killed Kotlin compile writes no incremental state, so killed reruns never converge on big modules like `:common:compileDebugKotlinAndroid`.
     ```bash
     tmux new-session -d -s nexxbuild 'cd apps/multiplatform && ./gradlew :android:assembleFossDebug --offline --max-workers=8 -Dorg.gradle.jvmargs=-Xmx6g > /tmp/build.log 2>&1; echo "GRADLE_EXIT=$?" >> /tmp/build.log'
     sleep 280; grep -E "GRADLE_EXIT|BUILD" /tmp/build.log | tail -2
     ```
     `background=true` + log polling is only enough for builds that fit inside ~5 min; use tmux for anything longer. Hermes cron one-shots are killed by the same window — not a substitute.
   - Verify `GRADLE_EXIT=0` in the log. Kotlin compilation succeeds independently of `assembleFossDebug`.

10. **Application ID & app name** — set `applicationId = chat.nexx.app` in `android/build.gradle.kts` to avoid conflicts with installed SimpleX (`chat.simplex.app`). Set `app_name` in BOTH places: android res (`values/strings.xml`, `values-ru/strings.xml` — launcher label) AND every moko MR locale file `common/src/commonMain/resources/MR/*/strings.xml` (~39 locales — in-app strings come from MR and override android res). Patch all locales, then prove zero remain:
    ```bash
    grep -rl '<string name="app_name">SimpleX</string>' apps/multiplatform/common/src/commonMain/resources/MR/*/strings.xml | wc -l   # must print 0
    ```

11. **Copy APKs to `~/apkexport/`** (byte size varies with build-cache state — never hardcode it):
    ```bash
    mkdir -p ~/apkexport
    cp apps/multiplatform/android/build/outputs/apk/foss/debug/*.apk ~/apkexport/
    ```
    Verify vendored classes actually landed in the APK (dex are split across classes.dex..classesN.dex — scan all):
    ```bash
    for i in $(seq 1 20); do d="classes$([ $i -eq 1 ] && echo '' || echo $i).dex"; unzip -p ~/apkexport/android-foss-arm64-v8a-debug.apk "$d" 2>/dev/null | strings | grep -q "com/narde/keyboard" && echo "FOUND in $d"; done
    ```

11b. **Ship APKs:** rename on copy to the standing convention `<Project>-<abi>-debug.apk` and send each to Telegram topic `-1004431090317:23616` via MTProto (Bot API caps files at 50 MB):
    ```bash
    cp android-foss-arm64-v8a-debug.apk ~/apkexport/NeXX-android-foss-arm64-v8a-debug.apk
    ~/.hermes/installs/tg-mtproto/venv/bin/python3 ~/Projects/TGSend/tg_send_file.py ~/apkexport/NeXX-android-foss-arm64-v8a-debug.apk "<caption>" -1004431090317 23616
    ~/.hermes/installs/tg-mtproto/venv/bin/python3 ~/Projects/TGSend/tg_verify.py <message_id>
    ```
    The telethon venv interpreter is `venv/bin/python3` — there is no `bin/python` directly under the install dir. On `SLOW_MODE` the sender sleeps and retries by itself; poll its log for `SENT id=`. Confirm delivery with `tg_verify.py <id>...` (prints `topic_ok=True`).

## Wiring androidMain-only screens into reachable UI

A screen placed only under `common/src/androidMain/` is invisible to the `commonMain` UI — commonMain cannot reference androidMain classes, so without a bridge the feature ships dead even when the module compiles. Bridge pattern (same shape as `AdvancedSettingsAppSection` in `SettingsView.kt`):
1. Declare `expect @Composable fun NeXXSettingsSection()` in the commonMain file that hosts the menu and CALL it in the composable body — the declaration alone wires nothing.
2. `actual` in the androidMain counterpart: render `SettingsActionItem`s whose click opens each screen via `ModalManager.start.showCustomModal { close -> Screen(viewModel) }`, constructing ViewModels with `remember { ... }` INSIDE the modal lambda from a singleton factory object (e.g. `NeXXServices`) — android-only deps (Room DB, repositories, engine) live only in this actual.
3. `actual` in the desktopMain counterpart: empty body `{}`.
4. Verify reachability in the built APK: `unzip -p <apk> classes*.dex | strings | grep -c <NewSectionName>` must be > 0.

## Pitfalls

- `git checkout origin/stable -- apps/multiplatform/common/src/androidMain/` reverts ALL local changes including untracked new files (backend files, ProxyEngineImpl). Recreate them after checkout if needed.
- Adding `actual`/`expect` via broad regex to every `val`/`var`/`fun` breaks declarations that exist on only one platform side — restore from `origin/stable` instead.
- `override suspend fun healthCheck(...)` cannot have default parameter values — remove them.
- `TextAlign.Center` resolves only via `androidx.compose.ui.text.style.TextAlign`.
- `SharingStarted.Lazily` resolves only via `kotlinx.coroutines.flow.SharingStarted`.
- `collectAsState()` returns the unwrapped value — calling `.value` on it causes type mismatch (`Any?` vs expected type).
- `Alignment.CenterVertically` on `Switch` requires `import androidx.compose.ui.Alignment`, not material3.
- `assembleFossDebug` fails if `libsimplex.so`/`libsupport.so` are missing from `cpp/android/libs/<abi>/` — CMake requires them.
- armeabi-v7a APK does not install on x86_64 emulator (`INSTALL_FAILED_NO_MATCHING_ABIS`); SimpleX does not ship x86_64 `.so`.
- Credentials/keys must not be stored — replace with `[REDACTED]` in logs and context.
- Gradle builds time out with default workers — use `--max-workers=1 --offline --stacktrace` with `GRADLE_OPTS="-Xmx4g -XX:MaxMetaspaceSize=1g"` for stable completion.
- **Offline cache when adding a NEW Gradle module to the fork:** never copy the source project's build.gradle.kts versions — take plugin versions from the fork's `settings.gradle.kts` pluginManagement (AGP 8.7.0, Kotlin 2.1.20; a source project on AGP 9.x will break the shared build). Pin every dependency to a version present in the cache: `ls /home/thomas/build/gradle/caches/modules-2/files-2.1/<group>/<artifact>/`. An uncached transitive fails the whole configuration — e.g. `androidx.compose.material3:material3:1.3.0` pulls `material-icons-core:1.6.0` (not cached): in a new module use `androidx.compose.foundation.text.BasicText` instead of material3 `Text`; compose 1.8.2 pulls `kotlinx-coroutines-core:1.7.3` (not cached): add explicit `implementation("org.jetbrains.kotlinx:kotlinx-coroutines-core:1.11.0")` and `-android` so resolution picks the cached higher version. A library-module manifest must NOT declare `package=` (AGP 8: `namespace` in gradle only). Plugins for a plain Android library module here: `com.android.library` + `org.jetbrains.kotlin.android` + `org.jetbrains.kotlin.plugin.compose` (all versioned in pluginManagement, apply without version).
- **Native .so module pattern (e.g. `:rustcore`):** a module that ships a compiled native lib uses `sourceSets["main"].jniLibs.srcDir("src/main/jniLibs")` plus a `preBuild`-hooked Exec task that builds the .so into `src/main/jniLibs/<abi>/` with declared inputs/outputs so it stays incremental. Full recipe (NDK linkers, per-project CARGO_TARGET_DIR, hex-based JNI contract, fallback bridge): `rust-cargo-development` skill, `references/android-jni-ndk.md`.
- **Never run a multi-minute build in a FOREGROUND terminal call or rely on `background=true` alone** — foreground is blocked/capped at ~420 s and background is SIGTERM'd at ~300 s (exit 143), killing Gradle mid-compile with no incremental progress saved. For any build that may exceed ~5 min, run it in a detached tmux session (`tmux new-session -d -s <name> '... > /tmp/build.log 2>&1; echo EXIT=$? >> /tmp/build.log'`) and poll the log with short foreground commands; `tmux kill-session -t <name>` when done. See `rust-cargo-development` `references/android-jni-ndk.md` «Long builds».
- **`:common` library module has no `foss` flavor** — only the `:android` app module does. The compile gate is `./gradlew :common:compileDebugKotlinAndroid`; `:common:compileFossDebugKotlinAndroid` fails with "task not found". APKs come from `:android:assembleFossDebug`.
- **Room `AppDatabase.getDatabase` inside a `private companion object` is invisible outside the file** — drop `private` from the companion before any screen or factory needs the DAOs, otherwise repositories cannot be constructed and the feature ships dead despite compiling.
- **Duplicate domain stacks must be consolidated to one and proven:** when both `chat.simplex.app.domain.proxy.*` (Rust-backed) and `chat.simplex.common.domain.proxy.*` exist, repoint ALL app-side imports to the app package, then grep the app source tree for `import chat.simplex.common.domain.proxy` and require 0 hits — one leftover import silently binds a screen to the non-Rust engine.
- **`setsid nohup ... &` is a verified alternative to tmux for long builds** when tmux is unavailable: detach fully (`setsid nohup ./gradlew ... > /tmp/x.log 2>&1 < /dev/null &`) and poll the log with short foreground sleeps. Gradle's on-disk cache persists across killed runs, so repeated detached attempts converge even if each one is SIGTERM'd.
- **FQ extension calls need an explicit receiver:** `androidx.compose.foundation.clickable(this, onClick = ...)`; and a local `private fun Modifier.clickable(...)` helper shadows the real import inside its own body — if the helper has no call sites, delete it instead of fighting the shadow.
- **A custom top-level `Flow.map` extension shadows `kotlinx.coroutines.flow.map`** and gets called without its receiver — delete the custom extension and `import kotlinx.coroutines.flow.map`.

## User preferences

- Reports and all output in Russian.
- `applicationId = chat.nexx.app`, app name `NeXX`.
- WireGuard is L3 tunnel, not SOCKS5 — honest refusal in code.
- Tor bridges fetched at runtime from bridges.torproject.org, never hardcoded.
- Shadowsocks prefers Xray/libv2ray outbound reuse, not separate ss-local.
- Backend package: `chat.simplex.app.domain.proxy.backends` (adapted from hermes-package's `chat.simplex.common.domain.proxy.backends`).
- NetworkSettingsScreen is a full-screen modal embedded in ProxySettingsScreen via `showNetworkSettings` state — no NavHost/navigation graph exists; do not attempt composable navigation routing.

## Output paths

- APK: `apps/multiplatform/android/build/outputs/apk/foss/debug/android-foss-arm64-v8a-debug.apk` and `android-foss-armeabi-v7a-debug.apk`
- Build log: `/tmp/build_nexx_*.log`
