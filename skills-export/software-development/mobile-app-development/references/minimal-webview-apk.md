# Minimal native WebView APK on this host (no Capacitor/Flutter)

Use when the app is a small web UI wrapped in a WebView and pulling in Capacitor
or Flutter is overkill.

## Environment (all preinstalled under ~/build)
```bash
export ANDROID_HOME=/home/thomas/build/android-sdk
export JAVA_HOME=/home/thomas/build/jdk/temurin-21   # AGP 9 needs JDK 17+
export GRADLE_USER_HOME=/home/thomas/build/gradle     # shared cache
export PATH=$JAVA_HOME/bin:/home/thomas/build/bin:$ANDROID_HOME/cmdline-tools/latest/bin:$ANDROID_HOME/platform-tools:$PATH
```
Cached and known-good: Gradle 9.8.2 (wrapper dist + `gradle` in ~/build/bin),
AGP 9.1.1, build-tools 36.0.0, platforms android-36/37, appcompat 1.7.0, webkit 1.12.1.
Pin exactly these versions — an uncached transitive dependency fails the whole
configuration when the cache is cold.

## Project skeleton (Gradle KTS)
- `settings.gradle.kts`: pluginManagement { google(); mavenCentral(); gradlePluginPortal() }, dependencyResolutionManagement { google(); mavenCentral() }, `include(":app")`
- root `build.gradle.kts`: `id("com.android.application") version "9.1.1" apply false` — nothing else
- `app/build.gradle.kts`: plugin `com.android.application`; namespace, compileSdk 36, minSdk 24, targetSdk 36; deps only `androidx.appcompat:appcompat:1.7.0` + `androidx.webkit:webkit:1.12.1`; compileOptions Java 17
- `local.properties`: `sdk.dir=/home/thomas/build/android-sdk` (gitignored)
- Manifest: `INTERNET` permission, `android:usesCleartextTraffic="true"` (ws:// to a LAN node), single exported launcher activity, `Theme.AppCompat.NoActionBar`
- Web UI in `app/src/main/assets/www/`; MainActivity loads `file:///android_asset/www/index.html` with JS + DOM storage enabled

## Pitfalls
- **Do NOT add the Kotlin Android plugin to a minimal app**: with AGP 9 the `kotlin` extension is already registered and applying `org.jetbrains.kotlin.android` fails with "Cannot add extension with name 'kotlin'". Write MainActivity in plain Java instead.
- **No Kotlin syntax in `.java` files**: `??`, `?.` don't compile — `??` fails with `illegal start of expression`; use ternary/null checks.
- **Long Gradle builds never in a foreground call (~420 s cap) and never via background=true (~300 s SIGTERM)**: both kill the compile with no incremental state saved. Run detached in tmux and poll the log:
  ```bash
  tmux new-session -d -s apkbuild 'gradle :app:assembleDebug --no-daemon --max-workers=4 > /tmp/apkbuild.log 2>&1; echo "GRADLE_EXIT=$?" >> /tmp/apkbuild.log'
  sleep 100; grep -E "GRADLE_EXIT|BUILD" /tmp/apkbuild.log | tail -2
  ```
  The on-disk Gradle cache survives killed runs, so detached retries converge.
- YAML gotcha in CI workflows: a literal `:` + space inside a step `name:` value breaks parsing — use `—` instead of `:` in names.
- Generate the wrapper for CI with `gradle wrapper --gradle-version 9.8.2` so `./gradlew` works on runners.

## Verify the APK before shipping
```bash
aapt dump badging app-debug.apk | grep -E "package:|uses-permission|launchable-activity"
unzip -l app-debug.apk | grep -E "assets/www|classes.dex"
unzip -p app-debug.apk classes.dex | strings | grep -c MainActivity   # > 0
```

## Export convention
Copy to `~/apkexport/<Project>-<abi>-debug.apk` (universal build → `-universal-debug.apk`); >50 MB goes via MTProto sender, not Bot API.
