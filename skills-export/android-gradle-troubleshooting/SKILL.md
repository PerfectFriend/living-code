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

## 5. KMP Module with Both `kotlin("multiplatform")` and `com.android.library`

Symptom: `:common:compileDebugKotlinAndroid` fails with `unresolved reference` for coroutines (`MutableStateFlow`, `stateIn`), Compose Material3, and stdlib (`toUnsignedInt`) — even though `./gradlew --debug` shows the dependencies in `debugCompileClasspath`.

**Diagnosis:** When a KMP module declares both `kotlin("multiplatform")` and `id("com.android.library")`, AGP takes over Android compilation and ignores KMP `sourceSets` dependencies (`api()`/`implementation()` in `commonMain`, `androidMain`). They appear in `debugCompileClasspath` via `--debug` but never reach the Kotlin compiler classpath.

This is a diagnostic clue, not a verified fix. Do not attempt to remove `com.android.library` unless you have confirmed it won't break desktop targets, `multiplatformResources`, or `buildConfig` generation — those require AGP.

### 4. Ambiguous Kotlin Compile Tasks
Error: `Cannot locate tasks that match ':app:compileDebugKotlin' as task 'compileDebugKotlin' is ambiguous.`

**Fix:** Use the full task name, e.g., `./gradlew compilePhoneDebugKotlin` (or variant matching your build flavors).

## Verification
After applying fixes, run:
```bash
./gradlew assembleDebug   # or assemblePhoneDebug
```
Expect `BUILD SUCCESSFUL`.

## Pitfalls
- Forgetting to re-run `./gradlew wrapper` after changing `distributionUrl` leaves the old wrapper JAR in place.
- Setting ANDROID_HOME but not exporting it (or using wrong path) leads to persistent SDK location errors.
- Mixing Windows and Unix line endings in scripts can cause intermittent failures; ensure all scripts are Unix line endings when working in Linux containers.

This skill captures the workflow used to fix the MatrixX build in this session.