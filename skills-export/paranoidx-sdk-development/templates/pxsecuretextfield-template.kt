# PXNode SDK Build Fixes — Collected Patterns

## AGP/Kotlin/Compose Alignment Table
| AGP Version | Kotlin Version | Compose BOM | `kotlin { jvmTarget }` |
|---|---|---|---|
| 8.5.x | 1.9.x | 2024.03.00 | "11" |
| 9.1.x | 2.0.x | 2024.09.00 | "21" |
| 9.3+ | 2.0+ | 2024.12.00+ | "21" |

## Fix: Unresolved `kotlinx.*`
```bash
# Add to build.gradle.kts dependencies {
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-core:1.8.0")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.8.0")
}
```

## Fix: CRLF Line Endings
```bash
# In repo root:
git config --global core.autocrlf false
find . -name "*.kt" -o -name "*.java" -o -name "*.kts" | xargs sed -i 's/\r$//'
```

## Fix: AndroidTest compilation failures
```bash
# Add to test dependencies {
    testImplementation("org.robolectric:robolectric:4.12.2")
    testImplementation("androidx.test:core:1.5.0")
}
```

## Known Test Failure: InviteLinkTest Base64 padding
- The test checks `uri.contains("=")` but URL-safe Base64 `withoutPadding()` produces no `=`.
- Fix: Modify test expectation to check key section only, or add `=` via `Base64.getEncoder().encodeToString()` if needed for that test only.
- Do NOT change the core `toUri()` logic.
```

Now create the template:
<tool_call>
<function=write_file>
<parameter=content>
# PxSecureTextField — Drop-in Replacement Skeleton

## Purpose
Replace every `OutlinedTextField(` with this skeleton. The wrapper renders a matrix-green non-focusable display panel + inbuilt MatrixStyleKeyboard on tap. System IME is architecturally impossible.

## Template (copy into each file that had OutlinedTextField)

```kotlin
// BEFORE: OutlinedTextField(
//     value = text,
//     onValueChange = { s = it },
//     colors = OutlinedTextFieldDefaults.colors(
//         backgroundColor = ...,
//         borderColor = ...,
//         textColor = ...
//     ),
//     modifier = Modifier.fillMaxWidth(),
// )

// AFTER: PxSecureTextField(
//     value = text,
//     onValueChange = { s = it },
//     placeholder = "Ввод скрыт от системного IME",
//     modifier = Modifier.fillMaxWidth(),
// )
```

## Key Differences
| Feature | OutlinedTextField | PxSecureTextField |
|---|---|---|
| System IME surface | ✅ Possible (user can trigger) | ✅ Impossible (non-focusable panel) |
| Default styling | `colors = OutlinedTextFieldDefaults.colors(...)` | Built-in matrix-green theme |
| Keyboard | Triggers system IME | Renders own MatrixStyleKeyboard on tap |
| `colors` parameter | Required (blocks migration) | Removed — wrapper provides styling |
| Accessibility | Standard | Non-focusable display container |

## Auto-Import
After replacing the function call, add this import if not present:
```kotlin
import com.example.ui.components.PxSecureTextField
```

## Verification
- `grep -c "OutlinedTextField(" <file>` should return 0 after migration
- `grep -c "PxSecureTextField(" <file>` should equal original `OutlinedTextField(` count
- App builds: `gradle compileDebugKotlin --console=plain` exits 0
- On device: no GBoard surface anywhere in the app