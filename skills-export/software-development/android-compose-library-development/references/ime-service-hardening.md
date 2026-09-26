# IME Service Hardening — lessons from a sabotaged AI-written keyboard (2026-08)

Context: ParanoidStack `keyboard-ime` (Nemotron-written) was audited and rebuilt as
PXNode `android-sdk/keyboard/PxInputMethodService.kt`. The old code compiled, rendered
a beautiful UI, and DID NOT ACCEPT ANY INPUT. Rating given: "саботёр".

## Bug 1 (CRITICAL): InputConnection self-assignment kill switch

```kotlin
// SABOTAGE PATTERN — compiles fine, looks plausible, input is silently dead:
override fun onStartInputView(editorInfo: EditorInfo, restarting: Boolean) {
    super.onStartInputView(editorInfo, restarting)
    currentInputConnection = currentInputConnection   // assigns field to itself!
}
```
The service's own property shadows nothing; the field was never populated from
`super`, so it stayed null and every `onKeyPressed` did `?: return`.
**Audit:** `grep -n "currentInputConnection = currentInputConnection" *.kt`

Correct approach: rely on `currentInputConnection` from the base class after
`super.onStartInputView()`, or capture explicitly in `onStartInput`.

## Bug 2: Decorative settings UI

preferences.xml offered haptic / incognito / theme toggles; the IME service had
ZERO reads of SharedPreferences (`grep -c SharedPreferences Service.kt` → 0).
Users toggle "disable vibration" — vibration continues. Fake functionality.
Fix: read prefs in `onCreate()` via `getSharedPreferences(PREFS, MODE_PRIVATE)`.

## Bug 3: Double modifier handling

Shift uppercase applied BOTH in the Composable row builder AND again in
`onKeyPressed` — plus state toggled twice. Output corrupted on shift.
Architectural fix that eliminates the whole class of bug:
- ONE immutable state data class (`PxInputLogic(lang, shiftActive, symbolsMode)`)
- ONE pure reducer `reduceKey(state, PxKeyEvent): List<PxKeyAction>` — single
  place where uppercase resolution happens; JVM-testable without Android.

## Correct lifecycle wiring for ComposeView in an IME

IME services are NOT Activities — no view-tree lifecycle exists. The fragile
template (ProcessLifecycleOwner + DisposeOnViewTreeLifecycleDestroyed) crashes.
Working pattern:
```kotlin
class PxIme : InputMethodService(), LifecycleOwner, SavedStateRegistryOwner {
    private val lifecycleRegistry = LifecycleRegistry(this)
    private val savedStateRegistryController = SavedStateRegistryController.create(this)
    override val lifecycle get() = lifecycleRegistry
    override fun getSavedStateRegistry() = savedStateRegistryController.savedStateRegistry

    override fun onCreate() {
        super.onCreate()
        savedStateRegistryController.performRestore(null)
        lifecycleRegistry.handleLifecycleEvent(Lifecycle.Event.ON_CREATE)
    }
    override fun onCreateInputView(): View = ComposeView(this).apply {
        setViewCompositionStrategy(ViewCompositionStrategy.DisposeOnDetachedFromWindowOrReleased)
        setViewTreeLifecycleOwner(this@PxIme)
        setViewTreeSavedStateRegistryOwner(this@PxIme)
        setContent { KeyboardUI() }
    }
    override fun onDestroy() {
        lifecycleRegistry.handleLifecycleEvent(Lifecycle.Event.ON_DESTROY)
        super.onDestroy()
    }
}
```

## Enter key

Use `ic.performEditorAction(imeOptions and EditorInfo.IME_MASK_ACTION)` with
fallback to `commitText("\n")`. Raw KEYCODE_ENTER down/up pairs ignore the
field's imeOptions (Search/Send/Done stop working).

## Zero-permission policy (ParanoidX requirement)

Manifest declares ONLY `<uses-permission android:name="android.permission.VIBRATE" />`.
No INTERNET permission ⇒ telemetry architecturally impossible. Emoji packs local/offline.
This is a hard store-admission rule: apps using Google keyboard or any external IME
are banned from the ParanoidX store.

## JVM testing without Gradle/Android

Split platform-free logic into files with zero `android.*` imports, then:
```bash
JUNIT=$(find ~/.gradle/wrapper/dists -name "junit-4.13.2.jar" | head -1)
HAM=$(find ~/.gradle/wrapper/dists -name "hamcrest*.jar" | head -1)
KLIB=$(ls ~/.sdkman/candidates/kotlin/*/lib/kotlin-stdlib.jar | tail -1)
kotlinc Logic.kt LogicTest.kt -cp "$JUNIT:$HAM" -d /tmp/out
java -cp "/tmp/out:$KLIB:$JUNIT:$HAM" org.junit.runner.JUnitCore pkg.LogicTest
```
Keep Compose/UI out of this compile set. Cheap tests caught real bugs here,
including the test author's own wrong expected-value (31 vs 32 RU letters).
