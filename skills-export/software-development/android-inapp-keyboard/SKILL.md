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

## Scaling to EVERY input field (owner rule: own keyboard everywhere, system IME nowhere)

When the requirement is "no system IME (Gboard) sees input anywhere in the app", do not wire the keyboard per-field — replace all text fields globally:

1. **Wrapper composable** (e.g. `ui/components/SecureTextField.kt`): signature-compatible with `OutlinedTextField` (must also accept `colors`, `textStyle`, `shape` — call sites pass them), internally `readOnly = true`, `onValueChange = {}`; on focus: `LocalSoftwareKeyboardController.current?.hide()` + register an `onKey` applier into a global bus (`object InAppKeyboardBus { var activeTarget by mutableStateOf<((StdKey) -> Unit)?>(null) }`). Key mapping: CharKey/Space append, Backspace dropLast, Enter (singleLine → no-op/send), `StdKey.Hide` → hide bus + system keyboard.
2. **Global overlay**: in the single-activity root (`MainActivity.setContent`) wrap the screen in `Box { GameScreen(...); InAppKeyboardOverlay() }` where the overlay renders `StandardKeyboard(onKey = bus.activeTarget)` when set. One overlay covers every screen.
3. **Bulk replacement**: `sed -i -E 's/\bOutlinedTextField\(/SecureTextField(/g; s/\bBasicTextField\(/SecureTextField(/g; s/([^a-zA-Z])TextField\(/\1SecureTextField(/g' <files>` + add `import …SecureTextField` to each file. Pitfalls: EXCLUDE the wrapper file itself (its internal `OutlinedTextField(` must stay); verify with `grep -rnE "OutlinedTextField\(|BasicTextField\(|[^a-zA-Z]TextField\(" app/src/main --include="*.kt" | grep -v SecureTextField.kt`; run `gradle :app:compileDebugKotlin` immediately after and add any missing wrapper params (`colors`/`textStyle`/`shape`) before anything else.
4. **Build gotcha**: `:app:validateSigningDebug` fails with "Keystore file …/debug.keystore not found" on a fresh checkout — generate it once: `keytool -genkeypair -keystore <project>/debug.keystore -storepass android -alias androiddebugkey -keypass android -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=Android Debug,O=Android,C=US"`.
5. **Verify in the built APK** (see `references/keyboard-privacy-audit.md`): merged manifest must contain NO `BIND_INPUT_METHOD` / `ACCESSIBILITY_SERVICE` intent-filters — `aapt dump xmltree --file AndroidManifest.xml app.apk | grep -iE "BIND_INPUT_METHOD|ACCESSIBILITY"` must be empty; plus the source grep for leftover system TextFields.

Note: the egui/winit app (`~/Projects/NeXX/app-rust`) does NOT get this treatment — winit text input on Android goes through the system IME `InputConnection`; an in-app Compose keyboard cannot replace it. Input privacy there requires building the chat UI in the Compose fork instead.

## Pitfalls

- Same-named types in different packages (`chat.simplex.app.domain.proxy` vs `chat.simplex.common.domain.proxy`, etc.) — import consistently from ONE package per file; a cross-package `as?` cast silently always returns null and the `?:` fallback then type-mismatches.
- `collectAsState()` already unwraps a StateFlow — never call `.value` on the unwrapped result.
- A local `Modifier.clickable` extension shadows the compose import and recurses — alias the import (`import androidx.compose.foundation.clickable as composeClickable`).
- Never hardcode APK byte sizes in docs/reports — they vary with build-cache state.
- The wrapper's `readOnly = true` is the actual system-IME blocker (a read-only field never summons Gboard); the bus+overlay only render OUR keyboard. Re-run the merged-manifest grep (`BIND_INPUT_METHOD`/`ACCESSIBILITY`) after EVERY rebuild, not once — a new dependency can re-introduce a service transitively.

## User preferences

- Reports and all user-facing output in Russian; no credentials in logs/context (`[REDACTED]`).
- APKs are copied to `~/apkexport/`; fork identity: `applicationId = chat.nexx.app`, app name `NeXX`.
- The user does not accept claims without evidence — verify integration in the built APK (dex scan), don't assert from source alone.
- **Owner rule (standing):** the system IME (Gboard) must not see user input in our apps — the in-app keyboard goes into EVERY text field, verified in the built APK's manifest (no IME/Accessibility services) and by source grep (no leftover system TextFields).
