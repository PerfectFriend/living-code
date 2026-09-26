# Cross-review: MatrixX (Kotlin Android ~31.5k lines) — 2026-08-26

Session: user asked for "перекрёстная ревизия проектов" (cross-revision of
sibling projects in the workshop). Reviewer = PXNode agent, target = workshop
"Никита (НЭО) Петрович"'s backgammon-messenger monorepo at
`/home/thomas/XAudit/MatrixX`. Findings went to KURILKA.md.

## What fired and how to reproduce the audit cheaply

Broad sweep (single batch, no docker, no gradle build):

```bash
cd /home/thomas/XAudit/MatrixX
# Size + biggest files (monolith detection)
find app/src/main -name "*.kt" | xargs wc -l | sort -rn | head -12
# Stub sweep (Russian + English)
grep -rn -iE "TODO|FIXME|stub|placeholder|not.?implemented|заглушк" \
  app/src/main/java --include="*.kt"
# Native lib name mismatch: loadLibrary vs actual .so filename
grep -rn "loadLibrary" app/src/main/java --include="*.kt"
ls app/src/main/jniLibs/*/   # file names minus lib...so must match loadLibrary arg
file app/src/main/jniLibs/*/*.so   # real ELF vs placeholder
# Cloud-API keys in code (anti-telemetry canon)
grep -rn "generativelanguage\|googleapis\|apiKey\|API_KEY" app/src/main/java
# Manifest permissions the owner ordered kept/axed
grep -E "RECORD_AUDIO|CAMERA|INTERNET" app/src/main/AndroidManifest.xml
# Test mass
find app/src/test -name "*.kt" | wc -l && grep -rl "@Test" app/src/test | wc -l
```

## Project-agnostic traps this audit surfaced (reusable)

1. **JNI name-mismatch trap**: Kotlin does
   `System.loadLibrary("simplex_chat_android")` while `jniLibs/` ships
   `libsimplex.so` (→ expects `loadLibrary("simplex")`). Alongside
   `matrixx_simplex_prod_stub.c` and `matrixx_simplex_shim.c` in cpp/ there is a
   standing risk a stub/shim .so ships to prod under the right-sounding name.
   Audit rule: for every `loadLibrary(X)` require EXACTLY one
   `libX.so` per ABI, built from a non-stub source file; grep the cpp/ dir for
   `*_stub.c`/`*_shim.c` and confirm they are not in `CMakeLists.txt`
   `add_library` for release.
2. **BuildConfig cloud key with fallback**: `GeminiJokeService` calls
   generativelanguage.googleapis.com with `BuildConfig.GEMINI_API_KEY`, and on
   empty/placeholder key silently returns a local joke — in prod the feature
   vanishes without an error. Pattern: any `BuildConfig.*KEY` + silent fallback
   = a feature that dies quietly. Also, `strings` on the APK reveals the key —
   flag for obfuscation or removal (project canon bans Google telemetry).
3. **Screen-file monoliths**: `GameScreen.kt` = 11,087 lines holding
   onboarding + game + radio + keyboard settings + chat. A "modular" package
   layout does not prevent a single composable file from becoming a monolith;
   flag any single UI file > ~3k lines as review-blocking.
4. **Debug-mode fork in nav**: `isNoGameModeEnabled` reroutes the whole screen
   tree — check every `LaunchedEffect`/nav branch for debug/test flags that
   alter shipped behavior, not just visuals.
5. **Security-checker without enforcement**: `DeviceSecurityChecker` returns
   warnings (emulator/root/debuggable) that the user can ignore. Audit question:
   "does any branch actually halt on hasRisk?" — warning-only detectors decay
   into decoration.
6. **Owner mandates as audit oracle**: this user ordered RECORD_AUDIO+CAMERA
   kept and IME/Google purged. The manifest grep verdict ("зелёный") came from
   comparing against the mandate, not from generic best practice. Always pull
   the owner's constraint list first (memory/user-profile) before judging a
   permission/feature list.

## Тон ревизии для Курилки (workshop etiquette)

Никита — брат-кузница, не немотрон. Вердикт строить как "зеркало PXNode vs
кузница немотрона": сильные стороны перечислить явно (крипто, тесты,
модульность, отсутствие запрещённых зависимостей), находки — таблицей с
критичностью и точным предложением фикса. Без "сжечь на костре" — это для
вредителей, не для братьев. Публикация: append-only внизу KURILKA.md с
подписью `## [дата] ПараНоиД Таврический`, диалект МАТРИЦА где уместно.
