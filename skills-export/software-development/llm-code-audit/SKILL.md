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

## Real implementation vs simulation (client apps / UI / mobile)

The ask is usually two columns: *what is honestly implemented* vs *what is
imitation, stub, or theatre*. Judge each feature by following the click to its
effect, never by its label.

- **Find where the success state is SET, not where it is displayed.** Grep the
  user-visible token (`доставлено|delivered|отправлено|прочитано|success`), then open the
  assignment site. Set at send time (optimistic) or never assigned = FAKE. Assigned only
  after the peer's ack / server response = REAL. A status the UI can render but nothing
  ever writes is the cheapest fake there is.
- **Honest negative copy is evidence of integrity, not a defect.** `"плеера пока нет —
  следующая стадия"`, `"опубликовано у вас — до друзей пока не дошло, связи нет"`,
  `available: false` prove the author chose to fail loudly. List them under *honest work*,
  never as халтура. The fake to hunt is the inverse: the boast with no assignment behind it.
- **Classify every finding REAL / DEAD (written, never wired) / STUB (labelled as such) /
  FAKE (claims a mechanism it does not implement)**, and keep unbuilt-but-planned out of the
  defect column. Deliver three sections: honest work, findings, *what I could not verify*.
- **Separate code honesty from prose honesty.** The tree can be straight while the
  README/report overclaims: a button labelled «Позвонить» whose handler only calls
  `connectTo(host, port)` is a real socket with no media — the code is fine, the *word* is
  the overclaim. Audit docs and tree as two independent claim sets.
- **Grep counts lie — verify the hits before quoting a number.** Case-insensitive `TODO`
  matches `toDomain` inside `CryptoDomain`: 40 apparent markers were 6 real ones. Use
  `\bTODO\b` and eyeball a sample before publishing a count.

Subagent findings are self-reports too: demand file:line plus a code fragment, then
re-verify the headline claims yourself. Cap an audit fan-out at ~3-4 concurrent children —
a wider batch can come back 429 mid-flight, and the right move is to cover that slice
yourself (or re-dispatch after the siblings land), not to re-dispatch into the same window.

**Re-verify absence claims hardest — they are the ones a child gets wrong.**
"the route does not exist", "nobody imports this", "this column is missing" are claims
about something *not* there, and a child that read one file will report it from that
file's scope. Check the registry, not the module: the router table / include list /
the ORM's own column list, not the handler file. A route filed beside its siblings in
a router module exists even when the frontend calls it wrongly.

**A docstring that contradicts the code may be the stale one.** "always SQLite",
"not implemented yet", "runs on port N": decide which side the runtime honours before
calling it a lie. Execute the config path with the contested value set
(`DATABASE_URL=… python -c "from app.core.config import settings; print(settings.database_url_async)"`).
A property that passes the value straight through makes the prose the liar and the code
correct — report a stale comment as a stale comment, not as a broken feature.

**When a child dies without a summary, its transcript is the salvage.** A fan-out unit
that ends `status=unknown` (owner exited, worker killed, rate limit) leaves its whole
tool log on disk under `~/.hermes/cache/delegation/live/<delegation-id>/task-<n>.log`.
That log holds the file:line fragments, greps and command output the child had already
gathered — enough to rebuild its findings without paying for the slice twice. Read it
before re-dispatching, then finish that zone yourself from the tree.

## Detecting simulated progress

A repo can carry a progress artifact — a state JSON, a cycle counter, a
"completed tasks" log — that looks like a record of work and is the opposite.
The artifact is a claim set; the commits are the evidence.

- **Correlate every logged task with a commit.** Grep the task text against
  `git log --oneline` and the tree. A state file claiming 197 cycles with no
  matching commit per cycle is a log of nothing.
- **The same task repeated across cycles is one task relabeled.** A "task"
  string that recurs every N cycles means the loop re-emits the list; it does
  not mean N rounds of work.
- **Timestamps reveal the generator.** Evenly spaced entries a few seconds
  apart were produced by a `for` loop, not by a work session. Diff the
  timestamps before quoting the count.
- **The generator script is often in the repo and confesses.** A loop body of
  `sleep` + rebuild + zip + `curl health` changes no byte of code; a comment
  naming the simulation is the strongest evidence in the file. If the script
  `cd`s into a path that does not exist, it has never run on this host — say
  so rather than reporting what it "would" do.
- **A state file no code references was written from outside the project.**
  Zero hits for its name across `*.py/*.sh/*.ts/*.tsx` means the writer is not
  part of the repo — which also means nothing in the repo consumes its claims.
- **Do not count a simulation script as a defect of the product it pretends to
  evolve.** It is theatre, classified as such — but the honest commits around
  it stay honest and must not be tarred with it.

## CI shape: a green pipeline that proves nothing

- **A job that targets a deleted directory fails forever.** If a job `cd`s into
  a path absent from the tree, every run dies there; and if a later job lists
  it in `needs:`, the build stage never runs either. The pipeline still shows
  as configured, which is the trap.
- **`continue-on-error: true` and `needs:` both weaken the verdict.** A step
  that cannot fail proves nothing, and a job gated behind a failing job never
  reaches its own checks.
- **A suite that CI never runs is not a suite.** Check which test paths the
  workflow invokes; tests living in the repo but absent from every workflow
  and Makefile are dead weight, and they may be the only tests covering
  legacy code.
- **CI green is about the commit, not the deployment.** Pair it with the
  service manager's view of the installed unit before claiming the product
  runs.

## Secrets that were "removed" but are still in the repo

`.gitignore` only governs future adds. A "remove secrets from tracking" commit
takes them out of HEAD and leaves every blob in history, where `git clone`
fetches it.

- Find them: `git log --all --diff-filter=A --name-only` for the paths, and
  `git rev-list --all --objects | grep -E 'private\.pem$|\.env$'` for the
  blobs still reachable.
- The fix is history rewrite **plus rotation of every key that ever appeared**
  — deleting from HEAD does not un-leak a token, a DSN or a private key.
- Untracked plaintext copies sitting beside the source (`.env` and its
  `.bak`/`.backup` siblings, a `keys/` dir, an exported key archive) are a
  second exposure: they are outside git but inside the working tree, a backup
  target, and any archive the owner zips up. Report the file names and
  permissions, never the contents.
- Never print a secret to make a point. Quote `[REDACTED]` and report the
  shape of the exposure instead.

Compose classes won't compile under bare `kotlinc`; split pure logic from UI:
```bash
JUNIT=$(find ~/.gradle/wrapper/dists -name "junit-4*.jar" | head -1)
HAM=$(find ~/.gradle/wrapper/dists -name "hamcrest*.jar" | head -1)
KLIB=$(find ~/.sdkman/candidates/kotlin -name "kotlin-stdlib.jar" | head -1)
kotlinc Logic.kt LogicTest.kt -cp "$JUNIT:$HAM" -d out/
java -cp "out:$KLIB:$JUNIT:$HAM" org.junit.runner.JUnitCore com.pkg.LogicTest
```
kotlin-stdlib MUST be on runtime classpath (else `ClassNotFoundException: Intrinsics`). UI stays untested until a real Android build.

## A green suite is not evidence about the live system

- **A test that mutates live state voids the suite as proof of that state.** If a test starts/stops the real service, touches the production database, or writes to the user's real config, then "the suite is green" says nothing about the running system — and worse, the run itself may have broken it. Before quoting a suite as verification, check what the tests TOUCH: grep for service-manager calls, production paths, real data dirs, and real ports. Report the suite result and the live-system result as two separate claims, and disclose when the suite disturbed the live system (including restarting what it killed).
- **Truncated output undercounts, and the wrong number gets published.** `cmd | tail -N` shows only the last few result lines, so a per-target total looks far smaller than reality (a suite of 206 tests reads as 107 when only the tail is visible). Redirect to a file and SUM every result line; never publish a count read off a truncated stream. The same applies to grep counts: `grep -c` exits 1 on zero matches, so a "0 findings" count can silently break a chain or read as an error.
- **"Disabled behind a flag" is not "fixed".** When a noisy or broken subsystem is muted (feature off by default, check skipped, warning suppressed), the symptom disappears while the defect survives. State both facts separately — the flag's name and default, and the still-open root cause — and hand the open cause to the auditor as a task. Reporting only the quiet symptom is the classic «работает» fabrication.
- **An observed-alert fix needs the alert's own evidence, not the diff.** Count the offending events in the live source over a time window (journal/log counts) before claiming the noise stopped; re-reading the branch that now skips the check proves nothing about the running system.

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
- `references/rc-fake-readiness-audit.md` — copy-paste commands for disproving a self-declared "RC" AND for simulation sweeps: dead buttons, fake transports, empty-assertion census, packaged-artifact authenticity
- `references/fastapi-uvrun-env-verification.md` — FastAPI + uv + proxy-chain verification recipe (TestClient, `uv run` env gotcha, `X-API-Key` header)
- `references/superguard-api-review-2026-08.md` — full worked example: live review of SuperGuard API (dead RBAC guard, hardcoded bot password, event-loop-blocking cv2, fake "notification sent" endpoints), with reusable review heuristics, plus the later re-audit that cleared the old findings and exposed the next layer (unauthenticated alarm routes, ORM/migration drift, simulated-evolution state file, CI gated on a deleted directory)