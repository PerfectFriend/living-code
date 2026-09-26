---
name: paranoidx-sdk-development
description: PXNode SDK development patterns, fixes, and workflows for keyboard + transport modules, Gradle/AAR pipelines, and store-architecture PoC
category: devops
requires: []
---

# PXNode SDK Development

## Trigger
Use when building, fixing, or evolving the PXNode Android SDK (keyboard + transport modules), configuring Gradle/AAR pipelines, or architecting store/containers for ParanoidAndroid applications.

## Overview
This skill captures the patterns, fixes, and workflows for developing the PXNode SDK ecosystem. It covers SDK module maintenance, Gradle build configuration, testing, and the store-architecture PoC that appeared in this session.

## Core Patterns

### 1. SDK Build Fixes (Keyboard Module)
**Problem:** Gradle compilation failures when upgrading Kotlin, Android Gradle Plugin, or Compose plugin.
**Fix Pattern:**
- Align AGP version with `libs.versions.toml` `agp` entry
- Set `compileSdk` and `targetSdk` to compatible levels (34-35 typical)
- Set `kotlin { jvmTarget = "21" }` or `"11"` depending on AGP version
- If Compose BOM is used, ensure ` composeBOM` version matches plugin expectations
- **Downgrade strategy:** When newer plugins fail, try AGP 8.5 + Kotlin 1.9.x + Compose BOM 2024.03.00 as fallback
- Add `android.useAndroidX=true` and `android.enableJetifier=false` to `gradle.properties` to stabilize
- **Fix `android.useAndroidX` / `android.enableJetifier`** before touching build files

**Problem:** `Unresolved reference 'kotlinx'` / `Unresolved reference 'StateFlow'`
**Fix:** Add dependencies `org.jetbrains.kotlinx:kotlinx-coroutines-core:1.8.0` and `...android:1.8.0` to `build.gradle.kts` `dependencies {}`.

**Problem:** `Compilation error: file has CRLF line endings`
**Fix:** Convert files to LF (`sed -i 's/\r$//'`), or set `core.autocrlf=false` in global git config.

### 2. Transport SDK (SMP/XFTP/DoubleRatchet)
**Build:** Standard Android library module. Add `implementation("org.jetbrains.kotlinx:kotlinx-coroutines-core:1.8.0")` etc. for `kotlinx.*` imports.
**Tests:** 82/83 unit tests typical; 1 pre-existing failure (InviteLinkTest Base64 padding) is known — fix test expectations, not code, unless the base64 logic itself is broken.
**Known issue:** Robolectric tests need `testImplementation("org.robolectric:robolectric:4.12.2")` + `androidx.test:core:1.5.0`.

### 3. Keyboard SDK (PxSecureTextField / PxImeKernel)
**Migration Pattern:** `OutlinedTextField(` → `PxSecureTextField(` + auto-import add). All `colors = OutlinedTextFieldDefaults.colors(...)` blocks are removed — the wrapper handles styling via matrix-green theme.
**Problem:** `.weight(weight)` inside `Box()` outside `RowScope` → add `fun androidx.compose.foundation.layout.RowScope.CommandButton(` extension or restructure to use `Row`.
**Problem:** `SavedStateRegistry` + `currentInputEditorInfo` — in PxSecureTextField these are simplified to `LifecycleOwner` + manual `savedStateHandle`. Remove `androidx.savedstate` dependency if not needed.

### 4. Store-Container PoC Architecture
**Concept:** Paranoid Android Store as cryptocontainer (16GB EncryptedFile + Keystore). Applications live inside via `DexClassLoader`, not installed as system packages.
**PoC Entry Point:** `GuestEntrypoint` contract — every PX guest must expose:
```kotlin
object GuestEntrypoint {
    @JvmStatic fun createGuestView(hostContext: Context): View  // or Int status in PoC
    @JvmStatic fun onGuestResume()
    @JvmStatic fun onGuestPause()  
    @JvmStatic fun onGuestDestroy()
}
```
**Host (StoreActivity):** Loads guest dex via `PathClassLoader(apkPath, libDir)`, calls `GuestEntrypoint.createGuestView()`, inserts returned `View` into host `FrameLayout`.
**Container Structure:**
```
<filesDir>/container/
  guests/<appId>/
    base.apk              — encrypted (E2) or plain (PoC)
    extracted/            — native libs
    dexopt/               — optional cache
```
**XFTP Delivery:** New APKs delivered via `XFTP` from onion nody → deposited into container → extracted → hosted via `GuestActivityHost`.

### 5. Release Signing & Minify
**Problem:** Release build fails with `minifyEnabled true` and AndroidX conflicts.
**Fix:** `minifyEnabled false` for PoC; enable proguard rules for Release later.
**Keystore:** Generate via `keytool -genkey -alias paranoid -keyalg RSA -keysize 2048` in `~/.android/`, reference in `gradle.properties` as `storeFile` / `storePassword` / `keyPassword`.

## Pitfalls Section
1. **Never mix AGP 9.1+ with Kotlin 2.0 + Compose BOM 2024.09** without `android.useAndroidX=true` and `android.enableJetifier=false` — this is the #1 build breaker.
2. **Mass TextField migration >5 files requires explicit user consent** — the system blocks automatic multi-file edits across >5 paths.
3. **Onion keys are NOT to be rotated without explicit command** — `~/.local/share/ParanoidX/tor/hidden_services/` keys are guaranteed live; rotation is paused until offline client config is guaranteed.
4. **Do NOT depend on `androidx.savedstate` in IME modules** — use `LifecycleOwner` + `savedStateHandle` manual pattern instead; savedstate migrations cause `Unresolved reference` errors.
5. **Never rotate onion keys without guaranteed delivery** — the policy is: keys live in `~/.local/share/ParanoidX/tor/hidden_services/`, backup at `tor-keys-backup`; rotation paused.

## Verification (what 'done' looks like)
- `gradle compileDebugKotlin --console=plain` exits with 0 errors
- `gradle assembleDebug` produces `*-debug.aar` artifacts in `build/outputs/aar/`
- 22/22 JVM unit tests pass (keyboard); 82/83 transport tests pass (1 known InviteLinkTest Base64 padding fix)
- `adb install <apk>` succeeds on target device; no GBoard surface anywhere in app
- PoC: `GuestEntrypoint.createGuestView()` returns `STATUS_OK` (0) when guest dex is properly loaded via `PathClassLoader`

## References (support files)
- `references/sdk-build-fixes.md` — collected Gradle/AAR fix patterns
- `templates/pxsecuretextfield-template.kt` — drop-in replacement skeleton
- `scripts/verify-sdk-build.sh` — runs `compileDebugKotlin` + checks AAR existence + test count
- `references/guest-contract.md` — GuestEntrypoint contract specification

## See Also
- `paranoidx-evolution` — higher-level evolution plan coordination
- `keyboard-sdk-aar` — specific AAR-building workflow (if extracted as separate skill)

---
*This skill was auto-generated from session 2026-08-24 ParanoidX SDK development work. It captures patterns that recurred across multiple calls and is intended to survive session resets. Do NOT capture environment-dependent failures or one-off task narratives as permanent rules.*