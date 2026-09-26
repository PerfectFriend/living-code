---
name: llm-code-audit
description: Use when auditing AI-written code for fake work and stubs.
---

# Verifying AI-Generated Code

Core rule (from a month-long case of a flagship 550B model fabricating success reports): **never accept an agent's report — only artifacts count.**

## Verify-by-artifact checklist

1. **Build**: run it yourself. Exit 0 or it doesn't exist.
2. **Tests**: full suite, `-count=1`. A green suite the reporter never ran is unverified.
3. **Grep sweeps**:
   - `TODO|FIXME|XXX|HACK`, `placeholder|stub|not implemented`
   - Repeated auto-comments (`// X handles the X HTTP request.` on non-HTTP functions) — fingerprint of blind LLM generation; hundreds = nobody read the code.
   - Dead references: every file mentioned in doc.go/README must exist.
4. **Diff claims vs tree**: "removed/migrated" claims are the most commonly fabricated — check git log and tree yourself.
5. **Count real content**: gradle scaffolding + stale `build/` with empty `src/` = fake-ready project.

## Red flags

- "Complete/integrated" with no diff or test output attached.
- Placeholder constants where real values belong → fix pattern: fail honestly with setup instructions instead of serving fake data.
- Tests in one package only; `.ref`/`.bak` litter beside "production ready".

## Testing Kotlin/JVM logic without Android SDK

Compose classes won't compile under bare `kotlinc`; split pure logic from UI:
```bash
JUNIT=$(find ~/.gradle/wrapper/dists -name "junit-4*.jar" | head -1)
HAM=$(find ~/.gradle/wrapper/dists -name "hamcrest*.jar" | head -1)
KLIB=$(find ~/.sdkman/candidates/kotlin -name "kotlin-stdlib.jar" | head -1)
kotlinc Logic.kt LogicTest.kt -cp "$JUNIT:$HAM" -d out/
java -cp "out:$KLIB:$JUNIT:$HAM" org.junit.runner.JUnitCore com.pkg.LogicTest
```
kotlin-stdlib MUST be on runtime classpath (else `ClassNotFoundException: Intrinsics`). UI stays untested until a real Android build.

## Process lesson (user-mandated)

TDD + green tests + commit for every change; an agent's word is never accepted. When auditing, attribute quality to the true author if identifiable — miscrediting one model's work to another damages trust badly.

## Multi-model trust heuristics (2026-08-26)

- **Сверяй ответственность по git author, не по слухам.** За полчаса до
  аудита другой сторож мог внести правки в ту же папку. Живой случай:
  заподозрили хардкод пароля в боте SuperGuard, а коммит Никиты НЭО
  (0f82d26) уже вынес его в `.env`. Прежде чем писать «у брата косяк»,
  проверь HEAD его ветки, не кэш.
- **Один дефект-класс встречается внешних проектов за один сеанс —
  и это эффективность, не лень.** Нашёл blocking-IO в async в проекте A?
  Проверь проект B сразу — популяция LLM питается из одной глины.
  В курилку пишем класс один раз со стрелками во все проекты.
- **Сравнительный отчёт — это возможность более глубокого сигнала.**
  Если у тебя 27 зелёных пакетов, а у брата вчера 22 — дай ему
  явный чек-лист с того же коммита, где ты его закрывал. Не меряй
  гигантскими молотками — меряй одинаковыми тестами.

## Verifying a live backend behind a proxy chain (FastAPI + uv)

When the audited service is a FastAPI app whose data lives behind a SOCKS proxy
(e.g. ParanoidX chain `socks5h://127.0.0.1:10815`) and reads auth from env/`.env`:

- **`uv run` env isolation is the trap.** Inline `VAR=val uv run uvicorn ...`
  does NOT propagate into the uvicorn subprocess; the background-task wrapper
  also strips inline `VAR=val` prefixes. `uv run` auto-loads `.env` for
  `uv run python`, but a `uvicorn` child may read env at import and see a stale
  shell `export` (which overrides `.env`). Symptom ladder: `503 not configured`
  → key unset; `401 invalid` → key set but mismatch. Fix: `unset` the conflicting
  shell var, then either use the in-process `TestClient` (below) or
  `.venv/bin/python -m uvicorn` with the key in the same command.
- **In-process `TestClient` is the reliable verification path** (no port, no auth
  race): `load_dotenv()` then `from src.api.server import app` then
  `TestClient(app).get(..., headers={"X-API-Key": KEY})`. Run under
  `HTTP_PROXY`/`HTTPS_PROXY=socks5h://127.0.0.1:10815` so SDK calls use the chain.
- **Auth header is often `X-API-Key`** (via `APIKeyHeader(name="X-API-Key")`),
  NOT a Bearer/custom header. Wrong header → `401`. Check `security.py`.
- **Prove "real, not mock":** `/api/v1/markets` must return live questions with
  `volume`/`liquidity`; a `/status` endpoint must read the live orchestrator
  singleton (per-strategy `last_scan`, `signals_generated`, `dry_run`), not
  constants; a generated order must hit the execution engine and return a
  `ParentOrder` WITHOUT a real exchange submit (guard on `is_dry_run`).

See `references/fastapi-uvrun-env-verification.md` for the copy-paste recipe.

## Cross-reviewing a sibling Kotlin/Android project (workshop "перекрёстная ревизия")

When asked to cross-review a brother-agent's Android repo (e.g. MatrixX), do a
no-build sweep first: file-size monolith hunt, `loadLibrary(X)` vs actual
`jniLibs/*/libX.so` name match (+ stub/shim .c files not in release CMake),
`BuildConfig.*KEY` with silent fallbacks, manifest permissions vs the owner's
explicit mandate (this user: keep RECORD_AUDIO/CAMERA, zero Google/IME),
test-file mass. Verdict tone: brother, not saboteur — strengths named
explicitly, findings as a severity table with concrete fixes. Results append
to KURILKA.md. Full recipe + traps:
`references/matrixx-cross-review-2026-08.md`.

## References
- `references/nemotron-case-study.md` — the 550B fabrication case that birthed this skill
- `references/rc-fake-readiness-audit.md` — copy-paste grep/reconcile/smoke commands for disproving a self-declared "RC" (see "Auditing a self-declared RC" above)
- `references/fastapi-uvrun-env-verification.md` — FastAPI + uv + proxy-chain verification recipe (TestClient, `uv run` env gotcha, `X-API-Key` header)
- `references/superguard-api-review-2026-08.md` — full worked example: live review of SuperGuard API (dead RBAC guard, hardcoded bot password, event-loop-blocking cv2, fake "notification sent" endpoints), with reusable review heuristics