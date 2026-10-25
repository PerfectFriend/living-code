---
name: android-gradle-troubleshooting
description: "Fix Android Gradle build issues: wrapper, version, SDK."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
tags: [android, gradle, build, troubleshooting]
metadata:
  hermes:
    tags: [android, gradle, build, troubleshooting]
    related_skills: []
---

# Android Gradle Troubleshooting

## When to Use
Use this skill when encountering Gradle build failures in Android projects, particularly:
- Wrapper script execution errors (line endings)
- Gradle version compatibility issues with Android Gradle Plugin
- Missing or misconfigured Android SDK location
- Ambiguous Kotlin compile task names

When working on Android projects in Hermes, you may encounter Gradle sync or build failures due to environment mismatches.

## Common Issues and Fixes

### 1. Gradle Wrapper Line Endings (CRLF)
If you see `/bin/sh^M: bad interpreter` or `gradlew: line 2: $'\\r': command not found`, the `gradlew` script has Windows line endings.

**Fix:**
```bash
# Remove CR characters and make executable
tr -d '\r' < gradlew.bak > gradlew && chmod +x gradlew
```

### 2. Gradle Version Too Old for Android Gradle Plugin
Error: `Minimum supported Gradle version is 9.3.1. Current version is 8.13.`

**Fix:** Update `gradle/wrapper/gradle-wrapper.properties`:
```properties
distributionUrl=https\://services.gradle.org/distributions/gradle-9.3.1-all.zip
```
Then re-run `./gradlew wrapper` to update the wrapper JAR.

### 3. Missing Android SDK Location
Error: `SDK location not found. Define a valid SDK location with an ANDROID_HOME environment variable...`

**Fix:** Set ANDROID_HOME to your Android SDK path:
```bash
export ANDROID_HOME=/home/thomas/Android/Sdk   # adjust path as needed
```
Alternatively, create `local.properties` in the project root:
```
sdk.dir=/home/thomas/Android/Sdk
```

### 4. CI step fails with `Failed to find package 'tools'`
Symptom: the `android-actions/setup-android@v3` step exits 1 with
`Warning: Failed to find package 'tools'` and every later step (lint, tests,
assemble, APK upload) is skipped, so the job fails before it touches your code.
The action's default input is `packages: 'tools platform-tools'`, and the legacy
`tools` package was removed from the SDK repository.

**Fix:** name the packages explicitly, matching `compileSdk`:
```yaml
- uses: android-actions/setup-android@v3
  with:
    packages: 'platform-tools platforms;android-36.1 build-tools;36.0.0'
```
`compileSdk { version = release(36) { minorApiLevel = 1 } }` needs
`platforms;android-36.1`, not `platforms;android-36`. Confirm an id before pinning
it: `sdkmanager --list | grep 'platforms;android-36'`.

### 5. Roborazzi golden fails intermittently ("image is changed", a few pixels)
Symptom: `verifyRoborazziDebug` fails right after a successful
`recordRoborazziDebug`, and the diff sits in a different spot every run.
Cause: the component draws random content (`(1..20).random()`, `Random.Default`),
so no two renders can ever match — the golden is untestable by construction.

**Fix:** add a determinism seam: a `random: Random = Random.Default` parameter on
the composable, threaded into the drawing code, and pass `Random(0xF00D)` from the
test. Default behaviour is unchanged, so the change is additive and safe. To find
the culprit, diff the recorded image against `app/build/outputs/roborazzi/<name>_actual.png`
with Pillow and print the bounding box of the differing pixels.

### 6. KMP module with both `kotlin("multiplatform")` and `com.android.library`

Symptom: `:common:compileDebugKotlinAndroid` fails with `unresolved reference` for coroutines (`MutableStateFlow`, `stateIn`), Compose Material3, and stdlib (`toUnsignedInt`) — even though `./gradlew --debug` shows the dependencies in `debugCompileClasspath`.

**Diagnosis:** When a KMP module declares both `kotlin("multiplatform")` and `id("com.android.library")`, AGP takes over Android compilation and ignores KMP `sourceSets` dependencies (`api()`/`implementation()` in `commonMain`, `androidMain`). They appear in `debugCompileClasspath` via `--debug` but never reach the Kotlin compiler classpath.

This is a diagnostic clue, not a verified fix. Do not attempt to remove `com.android.library` unless you have confirmed it won't break desktop targets, `multiplatformResources`, or `buildConfig` generation — those require AGP.

### 7. Configuration cache entry discarded: "cannot serialize Gradle script object references"

Symptom: a build that otherwise succeeds ends with `N problem was found storing the configuration cache` and `Configuration cache entry discarded with N problem.` The message names a task, e.g. `Task ':app:downloadBinaryAssets' of type 'org.gradle.api.DefaultTask': cannot serialize Gradle script object references as these are not supported with the configuration cache.`

Cause: a custom task captures a reference to the Gradle script object (typically a build-script property or closure) at configuration time. Such references cannot be serialized into the cache entry, so Gradle throws the whole entry away on every run.

Workarounds, in order of preference:
- Run the affected goal with `--no-configuration-cache` to get a clean signal while you investigate — the cache problem is orthogonal to the real task failure and adds noise.
- If the task is a build-time asset/binary downloader, make it cacheable by declaring its outputs (`@OutputDirectory`/`@OutputFile`) and reading configuration values through injected `Provider`s instead of capturing script references.
- Confirm the state afterwards: a successful run should end with `Configuration cache entry stored.`; `discarded` means the problem is still there.

### 8. Ambiguous Kotlin Compile Tasks
Error: `Cannot locate tasks that match ':app:compileDebugKotlin' as task 'compileDebugKotlin' is ambiguous.`

**Fix:** Use the full task name, e.g., `./gradlew compilePhoneDebugKotlin` (or variant matching your build flavors).

## Verification
After applying fixes, run:
```bash
./gradlew assembleDebug   # or assemblePhoneDebug
```
Expect `BUILD SUCCESSFUL`.

## Pitfalls
- A linter task reporting `UP-TO-DATE` right after you edited files means Gradle decided the inputs did not change; re-run it with `--rerun-tasks` before claiming the gate is green.
- Report files under `build/reports/` can be left over from an earlier successful run: a report showing "0 findings" does not mean the last build was clean. Check the report mtime against the build output before quoting it, and force a fresh run (`--rerun-tasks`) to regenerate it.
- Forgetting to re-run `./gradlew wrapper` after changing `distributionUrl` leaves the old wrapper JAR in place.
- Setting ANDROID_HOME but not exporting it (or using wrong path) leads to persistent SDK location errors.
- Mixing Windows and Unix line endings in scripts can cause intermittent failures; ensure all scripts are Unix line endings when working in Linux containers.

This skill captures the workflow used to fix the MatrixX build in this session.