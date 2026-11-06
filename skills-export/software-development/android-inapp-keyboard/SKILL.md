---
name: android-inapp-keyboard
description: "Replace the system IME with an in-app Compose keyboard."
version: 1.0.0
author: Hermes Agent
license: MIT
tags: [android, compose, keyboard, ime, privacy, simplex-fork]
metadata:
  hermes:
    tags: [android, compose, keyboard, ime, privacy, simplex-fork]
    related_skills: [android-kmp-apk-build]
---

# In-app Compose keyboard instead of the system IME

## When to Use

Trigger: the user wants to drop the Google/system soft keyboard (Gboard) in favor of a custom in-app Compose keyboard — in the simplex-chat fork (`/home/thomas/simplex-fork-work/simplex-chat/apps/multiplatform`, e.g. vendoring `~/Projects/MatrixKeyboard` as `com.narde.keyboard.StandardKeyboard`) — or asks to audit a keyboard library for input interception before integrating it.

## Procedure

1. **Privacy audit FIRST** — `references/keyboard-privacy-audit.md`. A keyboard lib is integrable only if it has no network/socket/logging/persistence, no AccessibilityService/IME service, an empty manifest, and delivers every key event solely through a host `onKey` callback. Any other path that touches key text = refuse integration.
2. **Vendor the module into the fork:** create `keyboard/` with its own `build.gradle.kts` + empty `AndroidManifest.xml`, add `include(":keyboard")` to `settings.gradle.kts`, add `implementation(project(":keyboard"))` to `common`'s androidMain dependencies. Version rules (pluginManagement versions, deps pinned to the offline Gradle cache, no `package=` in manifest): see the "Offline cache when adding a NEW Gradle module" pitfall in `android-kmp-apk-build`.
3. **Fix library bugs before wiring UI:** grep each UI-mode state var (`grep -n "isSymbolsMode" file.kt`) and confirm it is actually assigned somewhere — a toggle that only fires a host callback the host ignores is a dead button (this exact bug made `?123` unreachable in the vendored keyboard).
4. **Compose layout pitfalls** for custom key rows built with `Layout`:
   - `LocalDensity.current` is NOT readable inside the `Layout` measure lambda (not a @Composable context) — `MeasureScope` implements `Density`, so use `44.dp.roundToPx()` directly there.
   - `Constraints.fixed(w, constraints.maxHeight)` + `layout(w, constraints.maxHeight)` break when the parent is unbounded in height (e.g. a Column under an EditText gives `maxHeight = Infinity`) — bound it: `if (constraints.hasBoundedHeight) constraints.maxHeight else 44.dp.roundToPx()`.
5. **Integrate at the text field** (fork: `common/src/androidMain/kotlin/chat/simplex/common/platform/PlatformTextField.android.kt`):
   - In the `AndroidView` factory set `editText.showSoftInputOnFocus = false` — the system IME never pops on tap.
   - On focus: `hideKeyboard(editText)` and set show-custom-keyboard state; DELETE any `imm.showSoftInput(...)` call for this field — never call it.
   - Render `StandardKeyboard` in a `Column` directly under the `AndroidView`; wrap as `Box { Column { AndroidView; keyboard }; overlays }` so existing overlays stay on top.
   - Keep an `EditText` ref (`remember { mutableStateOf<EditText?>(null) }`, assigned in factory) and feed keys via `et.text.replace(selStart, selEnd, ch)` — this fires `doOnTextChanged` → `onMessageChange`, so `composeState` stays in sync with no manual writes. Backspace: delete selection, else char before cursor. `Enter` → `onDone()` (send). `StdKey.Hide` → clear focus + `hideKeyboard(et)`.
   - Hide the custom keyboard on focus loss and on the `freeFocus` (modal-open) path.
6. **Build & verify:** `./gradlew :keyboard:compileDebugKotlin :android:assembleFossDebug` with the offline/heap/background rules from `android-kmp-apk-build` step 9; confirm the keyboard classes are in the APK via the dex-scan command in step 10 of that skill; copy APKs to `~/apkexport/`.
7. **Improve → sync back → publish.** Bug fixes made in the vendored fork copy must be copied BACK into the standalone library project (e.g. `cp apps/multiplatform/keyboard/src/main/java/com/narde/keyboard/StandardKeyboard.kt ~/Projects/MatrixKeyboard/keyboard/src/main/java/com/narde/keyboard/`) — the two copies must not diverge, or the next vendoring pulls the old bugs back in. Then publish the standalone library as its own repo (`git init -b main`, `.gitignore`, commit, `gh repo create OWNER/in-app-keyboard --private`, push, verify server-side) with the doc layout in `references/library-publishing.md`. Remove superseded standalone docs instead of leaving two competing integration guides.

## Pitfalls

- Same-named types in different packages (`chat.simplex.app.domain.proxy` vs `chat.simplex.common.domain.proxy`, etc.) — import consistently from ONE package per file; a cross-package `as?` cast silently always returns null and the `?:` fallback then type-mismatches.
- `collectAsState()` already unwraps a StateFlow — never call `.value` on the unwrapped result.
- A local `Modifier.clickable` extension shadows the compose import and recurses — alias the import (`import androidx.compose.foundation.clickable as composeClickable`).
- Never hardcode APK byte sizes in docs/reports — they vary with build-cache state.

## User preferences

- Reports and all user-facing output in Russian; no credentials in logs/context (`[REDACTED]`).
- APKs are copied to `~/apkexport/`; fork identity: `applicationId = chat.nexx.app`, app name `NeXX`.
- The user does not accept claims without evidence — verify integration in the built APK (dex scan), don't assert from source alone.
