# Gradle/AGP/AndroidX Version Compatibility Fixes (2026-08-24/25 sessions)

## AGP vs Gradle version gate (the #1 blocker)
AGP declares a MINIMUM Gradle version. Symptom: `Minimum supported Gradle
version is 9.3.1. Current version is 9.1.0` from
`com.android.internal.version-check`. Fix: downgrade AGP in
`gradle/libs.versions.toml` (`agp = "8.5.0"`), NOT upgrade the wrapper.
AGP 8.5 works with Gradle 9.x fine; going the other way (bumping wrapper)
pulls a cascade of plugin rewrites.

## AGP 8.5 compatibility cascade (fix in this order, retry build after each)
1. `compileSdk { version = release(36) { minorApiLevel = 1 } }` — AGP 9-only
   DSL → replace with plain `compileSdk = 35`.
2. AndroidX deps requiring newer AGP: error text names them explicitly
   (`androidx.camera:* 1.5.0 requires 8.6.0`, `core-ktx 1.18.0 requires 8.9.1`).
   Downgrade each named dep to an AGP-8.5-era version:
   camera 1.3.4, core-ktx 1.13.1. NEVER blanket-bump versions.toml.
3. Kotlin compose plugin: with Kotlin 2.0 use
   `id("org.jetbrains.kotlin.plugin.compose")` instead of
   `composeOptions { kotlinCompilerExtensionVersion }`.
4. JVM target mismatch across modules → set
   `compileOptions/kotlinOptions jvmTarget = "21"` everywhere consistently.

## Compose compiler / friend-paths errors
Errors mentioning `friendPathsSet` or compose-compiler internals usually mean
Kotlin/Compose-plugin version skew. Aligning on Kotlin 2.0.0 + matching
compose plugin version resolves it.

## Multi-module monorepo pattern that works
Root `settings.gradle.kts` with `dependencyResolutionManagement { FAIL_ON_PROJECT_REPOS }`
+ per-module build.gradle.kts. Modules built by one command from root:
`gradle :moduleA:build :moduleB:build`. One top-level local.properties
(`sdk.dir=`) suffices when building from root.

## Robolectric for JVM tests of android-dependent code
Add to library module: `testImplementation("org.robolectric:robolectric:4.12.2")`
+ `testImplementation("androidx.test:core:1.5.0")`. Without it, tests importing
RobolectricTestRunner fail with "Unresolved reference 'robolectric'".

## Plain-Kotlin guest/JVM module compiling android.* APIs
For code referencing android classes but built as a plain Kotlin jar:
compile against hand-written Java stubs of the android classes (stub
Context/View/etc. with no-op methods), packaged as
`compileOnly(files("libs/android-stubs.jar"))`. At runtime real android classes
come from the host process (e.g. DexClassLoader container host).
Do NOT try `implementation("android.util.Log")` style coordinates — they don't exist.

## Test bugs are also bugs
A failing test may be a test defect, not code defect (example: asserting the
WHOLE URI has no '=' while the query string legitimately contains 'name=').
Scope assertions to the section under test, not blanket contains().

## Kotlin JVM module + stubs gotchas
- Kotlin's `Unresolved reference 'android'` on imports means the stub jar is
  not on compileOnly classpath — check jar actually exists at referenced path.
- Kotlin property syntax (`textView.text = ...`) needs getters/setters on
  stubs; if stubs expose only setters, write explicit method calls instead.

## Mass TextField migration pattern (system-IME ban)
To eliminate system IME surface in an app with many text fields:
1. Build ONE drop-in composable wrapper (e.g. PxSecureTextField) matching the
   OutlinedTextField call-shape; internally non-focusable display panel +
   custom keyboard.
2. Scripted migration: replace `OutlinedTextField(` → wrapper name, strip
   multi-line `colors = OutlinedTextFieldDefaults.colors(...)` blocks via
   regex `\n\s*colors\s*=\s*OutlinedTextFieldDefaults\.colors\((?:[^()]|\([^()]*\))*\)\s*,?`.
3. Auto-insert missing import after package line:
   `sed -i '0,/^import /s//import <wrapper>\nimport /' file.kt`.
4. Verify zero remaining focusable fields: grep for OutlinedTextField|BasicTextField.

## Go test-harness lessons (PXNode P5 test-harness push, 26.08)
- **Go mutex is NOT reentrant**: wrapper method that locks then delegates to
  other methods locking the same mu deadlocks silently (supervisor goroutine
  hangs forever). Fix: unlock before delegating (`mu.Unlock(); defer mu.Lock()`)
  or don't lock at wrapper level.
- **exec.CommandContext alone doesn't kill zombies**: pair with explicit
  `cmd.Start()` + `cmd.Wait()`; check `ctx.Err() == context.DeadlineExceeded`
  AFTER Wait to distinguish timeout from build error. Capture output into a
  bytes.Buffer instead of CombinedOutput when using Start/Wait.
- **Fail-closed config defaults**: never ship `"change-me-in-production"`
  defaults — validate at Load() and `os.Exit(1)` with an actionable message
  (openssl rand -base64 32). Applies to JWT secrets, Fernet keys, anything
  security-bearing.
- **Test count as progress metric**: PXNode went 22 → 28 green packages across
  one session by adding auth/crypto/protocols/state/common/simplex tests.
  Smoke-level is enough to start; `go test ./... | grep -c '^ok'` tracks it.
- **Kotlin object without package declaration compiles into default package**
  in dex (`LGuestEntrypoint;`) even if the file lives in a package dir — always
  verify with dexdump, see guest-container-poc-findings.md.

## Telegram multi-bot delivery (host with several bots)
When a host has MULTIPLE bot tokens (config.yaml bot vs .env bot), identify
which bot is IN the target group before sending: `getChat?chat_id=<id>` per
token. The wrong token returns "chat not found" — that means bot not member,
NOT group gone. Send APKs via sendDocument multipart with chat_id +
message_thread_id for forum topics. Verify identity with getMe first.

## KMP + AGP mixed module pitfalls (verified build-breakers)

- **Never use `configurations.all { exclude kotlin-stdlib* }` globally** — strips `kotlin-stdlib` transitively from `kotlinx-coroutines-core`, making `MutableStateFlow`, `stateIn`, `SharingStarted` unresolved in `androidMain` even though `--debug` shows the coroutine JAR on `debugCompileClasspath`. Narrow exclusions to specific modules (`security-crypto` only).

- **Room 2.6.1 `room-compiler` is incompatible with Kotlin 2.1.20+** — produces kotlinx-metadata v2.1.0 but Kotlin 2.1.20 supports max v2.0.0 (`Metadata instance has version 2.1.0, while maximum supported version is 2.0.0`). Remove `room-compiler` from kapt dependencies when using Kotlin 2.1.20+ with Room 2.6.1.

- **`kapt()` inside `sourceSets { androidMain { dependencies { } } }` does not register annotation processors** — use the top-level `dependencies {}` block instead. `add("kapt", ...)` also failed with KMP + AGP compatibility issues.

- **Don't apply `kotlin("android")` alongside `kotlin("multiplatform")`** — Gradle plugin conflict; KMP modules use only `kotlin("multiplatform")` with `com.android.library` applied separately.

