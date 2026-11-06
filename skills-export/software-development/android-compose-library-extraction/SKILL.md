---
name: android-compose-library-extraction
description: Use when extracting a Compose component into a lib module.
version: 1.0.0
author: Hermes Agent
license: private
metadata:
  hermes:
    tags:
      - android
      - compose
      - library
      - extraction
    related_skills:
      - android-compose-library-development
---

# Extracting Jetpack Compose components into reusable Android library modules

## When to use

Extracting a Compose UI component (or cohesive set of components) from an app module into a standalone Gradle library module so it can be reused across multiple Android projects without copying source files.

## Procedure

### 1. Create the library module directory
Create `keyboard/` (or descriptive module name) at project root, parallel to `:app`.

### 2. Write `keyboard/build.gradle.kts`
- `id("com.android.library")` — version managed in `pluginManagement` in settings.gradle.kts, not inline
- `alias(libs.plugins.kotlin.compose)`
- `compileSdk { version = release(36) { minorApiLevel = 1 } }`
- `minSdk = 24`
- `buildFeatures { compose = true }`
- Dependencies: Compose BOM, `ui`, `ui-graphics`, `ui-text`, `runtime`, `foundation`, `foundation-layout`, `material3`, `core-ktx`
- Do NOT set `targetSdk` (unresolved in AGP 9.1.1 DSL)
- Do NOT pin `kotlinCompilerExtensionVersion` (BOM manages it)

### 3. Write `keyboard/src/main/AndroidManifest.xml`
`<manifest package="com.example.library">` — package name only, no app-specific declarations.

### 4. Register module in `settings.gradle.kts`
- `include(":keyboard")`
- `pluginManagement { plugins { id("com.android.library") version "9.1.1" } }` — fixes AGP version conflicts between modules
- Declare repositories (google(), mavenCentral(), any private mirrors)

### 5. Add dependency in app module
`implementation(project(":keyboard"))` in `app/build.gradle.kts`

### 6. Extract the component into the library package
- Move the Compose component(s) into the library's package
- Design public API: sealed interface for key/action types, `@Composable` entry point with `onKey` callback parameter
- Library is purely presentational — host handles all side effects (text state, navigation, keyboard hiding via `LocalSoftwareKeyboardController`)
- Expose `StdKey`-style sealed type plus `StandardKeyboard(onKey, lang, modifier)` composable

### 7. Update call sites in the app
- Replace old component references with `com.example.library.StandardComponent(...)`
- Map library action types to host-specific handlers in `when` expressions
- Remove old component file from app source after verification

## Pitfalls

- `Modifier.weight()` is `internal` in Compose BOM 2024.09.00 → use `Layout` composable with manual `Constraints.fixed()` sizing instead. `weight` cannot be imported or used as a Modifier extension.
- `toPx()` and `roundToInt()` on `Dp` are unavailable in this Compose version → use fixed pixel constants (e.g. 8px for ~4dp spacing) or `LocalDensity.current`.
- `compileSdk = 36` / `targetSdk = 36` as Int literals fail → use `compileSdk { version = release(36) { minorApiLevel = 1 } }` and omit `targetSdk` entirely.
- AGP version conflict between `:app` and `:library` → declare `com.android.library` version in `pluginManagement` block of `settings.gradle.kts`, then use bare `id("com.android.library")` in module build file.
- `by remember { mutableStateOf() }` delegation fails to resolve → use `remember { mutableStateOf(...) }` with `.value` property access.
- `alias(libs.plugins.android-library)` with hyphenated key fails → use direct `id("com.android.library") version "9.1.1"` in `pluginManagement.plugins`.

## Verification

- `:library:compileDebugKotlin` passes
- `:app:compileDebugKotlin` passes with updated call sites (only pre-existing deprecation warnings, no new errors)
- Old component references (e.g. `MatrixKey`, `MatrixStyleKeyboard`) removed from app source; remaining matches only in documentation
