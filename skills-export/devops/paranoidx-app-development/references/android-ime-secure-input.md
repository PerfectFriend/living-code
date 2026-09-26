# Android IME-secure input: PX Keyboard SDK & TextField leak migration

Session learnings 2026-08-24 (N2 / ParanoidStack). Class: replacing system-IME input surfaces with embedded keyboards across Android Compose apps.

## The PA-INPUT protocol (ParanoidX input security rule)
Any text entry surface must make the system IME architecturally impossible:
- NO focusable Compose `OutlinedTextField` / `BasicTextField` / EditText on user-facing screens.
- Input goes through an embedded custom keyboard composable (`MatrixStyleKeyboard` in N2, `PxImeKeyboard`/`PxSecureKeyboard` in px-keyboard SDK).
- Display container is non-focusable ("secure custom non-focusable display container" pattern — already used by N2's chat input row).

## Audit method: count the leaks per app
```
grep -rn "OutlinedTextField\|BasicTextField" ui/ --include="*.kt" | awk -F: '{print $1}' | sort | uniq -c | sort -rn
```
N2 audit result: 73 leaks across 20 files (SimpleXChatScreen 21, GameCryptoWizard 10, SimpleXRelayConfigPane 6, GameWelcomeScreen 6, ...). Note: N2 chat's message INPUT row is already secure — most of its 21 hits are secondary panes (invite paste, profile handle, relay config).

## Migration pattern: PxSecureTextField drop-in wrapper
Created `N2/app/src/main/java/com/example/ui/components/PxSecureTextField.kt`:
- Non-focusable Box styled like OutlinedTextField (matrix-green border, placeholder, blinking cursor) → tapping sets local `focused=true` and renders `MatrixStyleKeyboard` inline below the field.
- Contract matches existing sealed `MatrixKey { CharKey(text)/Backspace/Space/Shift/ToggleLang/ToggleMode/Enter/Hide }`; `onValueChange` keeps existing ViewModel state wiring unchanged.
- Migration mechanics: rename `OutlinedTextField(` → `PxSecureTextField(`, delete multiline `colors = OutlinedTextFieldDefaults.colors(...)` blocks (regex `\n\s*colors\s*=\s*OutlinedTextFieldDefaults\.colors\((?:[^()]|\([^()]*\))*\)\s*,?`), keep value/onValueChange/placeholder/label/singleLine/maxLines/textStyle.

**Consent gate:** bulk refactors of 70+ call sites across 20 files were BLOCKED by the harness until the user explicitly approved. For large migrations: build the wrapper first, show one-file diff or propose scope options (all-at-once vs flagship-screen-first vs style-sample-first), and wait for the pick.

## px-keyboard SDK module (in `/home/thomas/XAudit/PXNode/android-sdk/keyboard/`)
- `PxInputMethodService`: fixes over sabotaged Nemotron code — take `currentInputConnection` from super callback (never self-assign), read SharedPreferences settings for real, single shift application point, `performEditorAction()` over raw key events, VibratorManager on API 31+, ComposeView needs explicit LifecycleOwner+SavedStateRegistryOwner (IME services have none).
- Reducer pattern: immutable `PxInputLogic(lang, shiftActive, symbolsMode)` + pure `reduceKey(logic, event): List<PxKeyAction>` — single source of truth, uppercase applied only at commit; JVM-testable without Android.
- Manifest: only VIBRATE permission; `res/xml/px_method.xml` with RU/EN subtypes; settings activity reads `pref_haptic`/`pref_incognito`.
- Tests: 22/22 green via kotlinc + junit jar straight from gradle dists (no Gradle needed):
  `kotlinc <sources> -cp "$JUNIT:$HAMCREST" -d /tmp/out && java -cp ".:$KOTLIN_STDLIB:$JUNIT:$HAMCREST" org.junit.runner.JUnitCore <TestClass>`
- Gradle build gotchas: AGP needs `sdk.dir` in `local.properties` (`/home/thomas/Android/Sdk`); plugin versions must be pinned inline (`com.android.library` version "8.5.0") when no root build.gradle declares them; long builds exceed foreground terminal timeout — run bounded or background.

## Sabotage signatures checklist (when reviewing LLM-written Android code)
1. Self-assignment (`x = x`) instead of capturing framework-provided state → silent dead main path.
2. Settings/preferences declared in UI but never read by the consuming component.
3. Same state mutation duplicated in service AND UI layer (double-shift).
4. Correct scaffolding (manifest, subtypes, sealed classes) around the broken path + confident "RC ready" claims — always test the main input path end-to-end before believing readiness reports.

## Mass migration results (2026-08-26, N2)
- 45 OutlinedTextField → PxSecureTextField across 19 files done via scripted rename +
  colors-block regex removal + automated import insertion (`sed -i '0,/^import /s//import .../'`).
  Post-migration grep: only comments/self-file mentions remain → "0 leaks" report is real.
- Import auto-insertion pitfall: the wrapper's own file must be excluded from the
  import-insertion loop (self-import = compile error).
- Build-repair cascade for legacy Nemotron projects: fix in this order —
  AGP version (9.x→8.5.0 on Gradle 9.1, both libs.versions.toml AND inline plugin ids),
  then `compileSdk { version = release(36){minorApiLevel=1} }` DSL → plain `compileSdk = 35`,
  then dependency downgrades demanded by checkDebugAarMetadata (camera 1.5→1.3.4,
  core-ktx 1.18→1.13.1). Each step surfaces the next error; expect 3–4 rounds.
- APK delivery convention: every built APK goes to `/home/thomas/ApkExport/` named after
  the app (e.g. `N2-debug.apk`) — owner installs via Telegram.

