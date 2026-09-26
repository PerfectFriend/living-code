# Gradle/JDK Compatibility Ladder — validated fixes (2026-08-24, PXNode SDK + N2)

Environment: system Gradle 9.1.0, Kotlin 2.2.0 launcher, JDK 21 (Temurin 21.0.4), Android Sdk at /home/thomas/Android/Sdk.

## The error cascade (fix in THIS order — each fix reveals the next)

1. **`Plugin [id: 'com.android.library'] was not found`**
   → Pin versions inline in the module's `plugins {}` block:
   `id("com.android.library") version "8.5.0"`, `org.jetbrains.kotlin.android` "2.0.0".
   No version = only works with a root build.gradle.kts declaring them.

2. **`Starting in Kotlin 2.0, the Compose Compiler Gradle plugin is required when compose is enabled`**
   → Add `id("org.jetbrains.kotlin.plugin.compose") version "2.0.0"` to plugins.
   → DELETE the whole `composeOptions { kotlinCompilerExtensionVersion = ... }` block
     (it conflicts with the bundled compiler in Kotlin 2.0+).

3. **`Configuration contains AndroidX dependencies, but android.useAndroidX is not enabled`**
   → `gradle.properties`: `android.useAndroidX=true`, `android.enableJetifier=false`,
     `org.gradle.jvmargs=-Xmx2g`.

4. **`Inconsistent JVM-target compatibility: compileDebugJavaWithJavac (17) vs compileDebugKotlin (21)`**
   → On JDK 21 set BOTH: `compileOptions { sourceCompatibility/targetCompatibility = VERSION_21 }`
     AND `kotlinOptions { jvmTarget = "21" }`. They must match exactly.

5. **`SDK location not found`** → `echo "sdk.dir=/home/thomas/Android/Sdk" > local.properties`.
   Watch for Windows paths (`C\\:\\Users\\...`) inherited from old backups — overwrite.

6. **App projects on AGP 9.x failing under Gradle 9.1**: `Minimum supported Gradle version is 9.3.1`
   or `Dependency 'androidx.camera:X' requires AGP 8.6.0` cascade →
   downgrade in `gradle/libs.versions.toml`: agp="8.5.0", camera*="1.3.4", coreKtx="1.13.1",
   and in app/build.gradle.kts replace new DSL `compileSdk { version = release(36) {...} }`
   with plain `compileSdk = 35`. Old AGP + old AndroidX is a consistent pair; do not mix.

## Kotlin redeclaration sweep (AI-written codebases)

Before building, grep for duplicate top-level declarations across files in one package:
- Same data class / same layout functions defined in two files (`PxKeyboardConfig`, `enRow1()`)
- Fix: keep ONE public copy, delete private duplicates even if `private` (they still conflict
  with public ones via overload ambiguity at call sites).

## Compose RowScope pitfall

`.weight(x)` inside a private @Composable that's called from a Row fails with
"Expression of type kotlin.Float cannot be invoked as a function" unless the composable
is a RowScope extension:
```kotlin
@Composable
private fun androidx.compose.foundation.layout.RowScope.CommandButton(...)
```

## InputMethodService compile fixes

- Don't implement `SavedStateRegistryOwner` on an IME service — needs extra artifacts;
  LifecycleOwner alone is enough for ComposeView.
- Use `ViewCompositionStrategy.DisposeOnDetachedFromWindow` (the
  `DisposeOnDetachedFromWindowOrReleased` variant may be absent in older compose BOMs).
- Inside `InputMethodService`, `EditorInfo` is NOT a field named `info` — use
  `currentInputEditorInfo` (capturing an `onStartInputView(info)` parameter in another
  method causes unresolved-reference cascades).

## Robolectric tests in library modules

`Unresolved reference 'robolectric'` → add
```
testImplementation("org.robolectric:robolectric:4.12.2")
testImplementation("androidx.test:core:1.5.0")
```
Also: Kotlin `ByteArray[i] = 0xFF` needs `.toByte()`; a test asserting "no '=' in URI"
must scope the assertion to the Base64 section, not the whole URI (query strings contain '=').

## Mass-migration pattern (OutlinedTextField → custom no-IME field)

```python
import re
s = s.replace('OutlinedTextField(', 'PxSecureTextField(')
pattern = re.compile(r'''\n\s*colors\s*=\s*OutlinedTextFieldDefaults\.colors\((?:[^()]|\([^()]*\))*\)\s*,?''', re.MULTILINE)
s, n = pattern.subn('', s)   # strips multiline colors blocks
```
Then auto-insert the import after `^import ` line via sed, then rebuild.
NOTE: mass edits >5 files require explicit user consent first (owner rule).
