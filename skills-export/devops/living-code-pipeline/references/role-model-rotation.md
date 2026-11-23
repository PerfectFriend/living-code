# Role → model rotation: measuring the best assignment instead of guessing

Owner mandate: run the whole Living Code protocol on a pool of cloud NVIDIA models, **deliberately
change which model plays each role from sprint to sprint**, then keep the assignment that measures
best. "Best" is measured, never guessed.

## 1. Single source of truth: `orchestration/rotation.json`

```json
{
  "provider": "nvidia",
  "cycle_seconds": 14400,
  "models": ["poolside/laguna-xs-2.1", "mistralai/mistral-large-4-1t-a52b",
             "stepfun-ai/step-5-preview", "minimaxai/minimax-m3.1-flash"],
  "model_ratings": {"poolside/laguna-xs-2.1": 74.7, "...": 0},
  "role_offsets": {"Аудитор": 0, "Кодер Project1": 1, "...": 0},
  "scheme": {},
  "slot_budgets": {"Аудитор": 900, "L3-Критик": 600, "...": 0},
  "phase": "training",
  "free_first": true,
  "premium_models": ["..."],
  "premium_roles": {"Роль": {"model": "...", "provider": "nvidia"}},
  "switch_criteria": {"1_данные": "...", "5_решение": "решение владельца"},
  "shadow_rate": 0.15,
  "shadow_models": {"Аудитор": "poolside/laguna-xs-2.1"},
  "scheme_note": "why this assignment was frozen",
  "experiment": true
}
```

- `models` — the pool, ordered by the owner's NVIDIA rating (highest first). Only cloud models:
  local llama services hang the machine and are out of the protocol.
- `cycle_seconds` — sprint length; `role_offsets` — one stable offset per role name (the name comes
  from the wrapper's `export LIVING_CODE_ROLE=...`).
- `scheme` — the **frozen** assignment role → model. Empty ⇒ experiment mode. A value is either a
  bare model id (provider = the file's `provider`) or an object `{"model": ..., "provider": ...}`
  for a role that runs on another provider — that is how a role is pinned to the free tier
  (`nous`) inside a scheme whose default provider is `nvidia`.
- `slot_budgets` — the role's slot window in seconds; the input to the fit rule in section 4.
- Resolution: `idx = (int(now // cycle_seconds) + role_offsets[role]) % len(models)`.
  Over 4 consecutive sprints every role meets every model, and within one sprint the roles sit on
  different models — the comparison happens under identical conditions.

## 2. Engine wiring

- Wrappers pass the literal `ROTATE` instead of a model id.
- The engine resolves `ROTATE` → model (scheme wins over rotation) and **prints the choice**:
  `🔄 Ротация моделей: роль «Аудитор» → <model> (rotation: цикл N, смещение роли K)`.
  A printed line is the only proof the intended model actually ran.
- The rating-ordered NVIDIA tail stays the fallback chain (see the model-routing rules).
- The frozen scheme model is the **head** of the chain: `[scheme model] + NVIDIA tail + free tail`.
  The scheme decides who runs; the tail decides who takes over when the head fails or times out.
- `check_roster.py` must be rotation-aware: a role whose wrapper contains `ROTATE` is validated
  against `rotation.json` (provider must be `nvidia`, every model in the allowlist), not against a
  hardcoded pin; the roster snapshot records `model: "ROTATE", rotation: true`.

## 3. Measurement: one JSONL line per run

Every run appends to `state/role_runs.jsonl`:

```json
{"ts":"...","role":"Аудитор","model":"poolside/laguna-xs-2.1","provider":"nvidia","rc":0,
 "duration_s":325.3,"mode":"rotation","note":"...","report":"аудитор-2026....md","report_bytes":2297,
 "quality":{"artifacts_checked":3,"has_receipts":true,"has_verdict":true,"findings":5,"lines":33},
 "pilot":false}
```

Signals that separate a real audit from a plausible-looking one:
`artifacts_checked` (declared evidence depth), `has_verdict` (the role's actual output present),
`has_receipts` (commands + their output), `findings` (depth of triage), `duration_s` (fits the
slot?), `rc` (did the slot deliver at all).

**Report attribution:** all roles share `reports/` and slots run concurrently — never attribute by
mtime. Use the role prefix (`_pick_agent_report(prefix, since)`) or an explicit path passed in the
environment. A wrong attribution silently credits another slot's report to this model.

**Failed runs must be recorded too.** A slot can end with a non-zero rc (invalid receipt rc=78,
timeout rc=124, SIGTERM). If the measurement record is written only on the success path, those runs
never reach `role_runs.jsonl`, and the ranking silently keeps only the models that happened to
finish. Write the record on every exit path, including non-zero ones: a missing row is a
measurement gap, not a good result.

## 4. Scoring and freezing the scheme

```bash
python3 scripts/role_score.py                 # table + per-role recommendation
python3 scripts/role_score.py --pilot-only    # controlled runs only
python3 scripts/role_score.py --live-only     # production runs only
python3 scripts/role_score.py --apply         # write the recommendation into rotation.json.scheme
```

Score = ok_rate + verdict/receipt evidence + declared artifacts depth + findings depth + report
size + speed. When the scheme is filled, the engine prefers it over rotation, so the pipeline stops
rotating and runs the measured assignment.

Decide the scheme only from runs that fit their slot: a model that consumes the whole slot budget
loses to a faster model of equal quality, because the slot still owes report writing, commit and
delivery.

### The fit rule, in numbers

A model may be assigned to a role only if its measured duration is ≤ `slot_budget − ~120 s`
(the headroom for report, commit and delivery). Two exclusions apply to the recommendation: a model
whose every measured run failed is a measurement of failure, not a candidate; and a role with no
fitting candidate gets **no** scheme entry ("без схемы") instead of the least-bad model that will
be killed at the slot timeout. Keep the role→window map inside the scorer — a scorer that does not
know the windows recommends models that get timed out on every run.

Measured slot fit (same task, one slot each):

| Model | Measured | Fits windows |
|---|---|---|
| poolside/laguna-xs-2.1 | 325 s, 3/3 success | 600 s and up |
| mistralai/mistral-large-4-1t-a52b | 669 s, deepest report (369 artifacts checked) | 900 s and up |
| minimaxai/minimax-m3.1-flash | 1164 s on the auditor task; timeout at 565 s in a 600 s slot | 1200 s and up only |
| stepfun-ai/step-5-preview | 2665 s | 2700 s slots only |

Consequence: a deep-but-windowed role (auditor) takes the deep model, every 600 s role takes the
fast model, the digest/summary roles take the free tier, and the two slow models stay out of live
roles — they remain only as chain tail. The owner's rating order decides the tail; the measurements
decide who plays each role.

## 5. Controlled pilot recipe

```bash
# one and the same task for every model in the pool
for M in <model1> <model2> ...; do
  LIVING_CODE_ROLE="Аудитор" LIVING_CODE_PILOT=1 \
  LIVING_CODE_PILOT_REPORT=/home/thomas/LivingCode/reports/pilot-auditor.md \
  LIVING_CODE_CRON_BUDGET=1500 \
  timeout 1500 python3 living_code_agent_wrapper.py "$(cat prompts/pilot_auditor.txt)" "None" "$M" "nvidia"
  cp reports/pilot-auditor.md "<scratch>/pilot-auditor-${M##*/}.md"
done
```

Pitfalls that make the pilot invalid:
- `next_job_id` must be `None` — otherwise the pilot triggers the next stage of the live chain.
- `LIVING_CODE_TELEGRAM` must be unset — otherwise every pilot run posts to the protocol topic.
- Copy each run's report aside immediately: the next model overwrites the same file.
- The live pipeline keeps running during the pilot, so live and pilot records must be separated in
  the statistics (`pilot: true`).
- Backfill early runs by hand if the attribution fix landed mid-pilot: the per-model report copies
  are the source of truth for quality metrics.
- The attempt timeout is **not** the model's timeout: while fallback models remain, the engine caps
  the first attempt at ~60% of the remaining slot budget (a 1500 s pilot ⇒ ~863 s for model #1). A
  timeout therefore means "did not fit this budget" — re-measure slow models with a larger budget
  and record both facts (time-to-fit, quality) before ranking.
- A pilot run that produced no report writes no quality metrics: keep the per-model report copy and
  backfill the record by hand.

## 6. First measured signal (auditor role, same task, one slot)

### Live rotation signal (23.11.2026, production slots)

- `poolside/laguna-xs-2.1` — auditor slot: rc=0, 169 s, verdict + receipts present.
- `minimaxai/minimax-m3.1-flash` — critic slot: **rc=124 (timeout) at 565 s**; the earlier pilot on
  the auditor task also ran out of budget. Two timeouts in a row ⇒ minimax does **not** fit long
  agentic roles (auditor / coder / Lord) in a 900–1200 s slot. Keep it for short mechanical roles
  only, or drop it from the rotation — it is 4th in the owner's rating table (20.5 tok/s) but the
  rating does not predict slot fit.
- A free model in a live slot: rc=0, 329 s, report accepted.

| Model | Time | Report | artifacts_checked | Verdict | Receipts with commands |
|---|---|---|---|---|---|
| laguna-xs-2.1 | 325 s | 2.3 KB | 3 | yes | no (summary only) |
| mistral-large-4 | 669 s | 3.5 KB | 369 | yes | yes (AST scan, git history, Laya triage) |

Reading: the deeper model costs twice the slot time but supplies the evidence the Evidence Gate
asks for; the fast model reaches the same verdict but declares little evidence. Role assignment
must weigh both axes, and the next step is the same comparison for the coder roles, where the live
rotation accumulates the data automatically.

## 7. Free tier: cheap horses at the end of the chain

`rotation.json` may declare a free tier next to the rated pool:

```json
"free_models": ["upstage/solar-mini4:free", "stepfun/step-3.7-flash:free", "qwen/qwen4-max:free",
                 "tencent/hy4-flash:free", "meituan/longcat-2.5:free"],
"free_roles": ["Искатель Дайджест", "Топик 252"],
"free_offsets": {"Искатель Дайджест": 0, "Топик 252": 2}
```

- Roles listed in `free_roles` rotate over the free models; every other role keeps the rated pool.
- The engine chain becomes `[requested] + NVIDIA tail + free tail` — the free tier is the last
  resort, never the head.
- Free models are served under their own provider (`nous`), so the engine needs a
  provider→profile entry for it and the fallback chain must carry `(model, provider)` pairs, not
  bare model ids. The `:free` suffix is part of the id and is provider-scoped.
- Prove the route through the engine, not with a raw probe: the engine validates the inference
  receipt, and the receipt's provider must equal the tier's provider, otherwise the slot is
  rejected as a provider substitution.
- Free rosters rotate and shrink — re-run the free-model scan before relying on a specific id, and
  never let a banned family in through the free tier (the ban applies through every provider).
  Scan script: `~/.hermes/skills/mlops/llm-resilience-ops/scripts/scan_free_models.py` (writes a
  per-model HTTP-200 + latency table; 5 Nous ids were live on 23.11.2026).

### Measured free-tier behaviour (23.11.2026)

- Direct probe: `hermes -z '...' --model upstage/solar-mini4:free --provider nous` → answer in
  4.8 s; a repeat probe 7.2 s. Through the protocol engine the same model completed a full slot
  with an accepted receipt (rc=0, 6 API calls, 329 s).
- **Free models are slow in agentic loops, not in single calls.** The same model that finished a
  slot in 329 s left a second run hanging past 600 s (killed). Cap one free attempt so a free
  model can never eat a whole slot: the engine uses `NOUS_ATTEMPT_TIMEOUT` (default 420 s,
  override with `LIVING_CODE_NOUS_ATTEMPT_TIMEOUT`) and then moves to the next model of the chain.
- Free ids are provider-scoped: the same `:free` id under a different provider is a different
  route, and the receipt's provider must equal `nous` or the engine rejects the slot.

## 8. Scheduled score report

`scripts/wrappers/role_score_report.sh` writes the scoring table (section 4) into the reports
folder on a schedule, so the ranking is visible without asking. It must call `role_score.py`
read-only — never with `--apply`; the scheme is frozen by the owner, not by a cron tick.

## 9. Shadow sampling: keeping the frozen scheme honest

A frozen scheme stops learning the moment `experiment` is turned off — the data stream dries up and
the assignment stays frozen on its first lucky measurement. Keep a small share of runs on a
**measured alternative**:

```json
"shadow_rate": 0.15,
"shadow_models": {"Аудитор": "poolside/laguna-xs-2.1",
                  "Кодер Project1": "mistralai/mistral-large-4-1t-a52b"}
```

- The alternative is chosen explicitly per role, never at random from the pool: a random pick can
  land on a model that does not fit the role's window and the shadow then yields nothing but
  timeouts.
- The lottery is bound to the **sprint index** (`hash(cycle:role:p)`), not to the launch second:
  every slot starts in the same second of every cycle, so a per-second draw would return the same
  verdict forever and the shadow would never fire.
- The shadow run is recorded like any other run (`mode: "shadow"`) so the comparison is measured,
  not anecdotal.
- Verify the distribution before trusting it: simulate N sprints by stepping `time.time()` and
  count the shadow hits (a 0.15 target on 200 sprints landed at 19% — hash variance, fine).
- Turn the shadow off when the owner freezes the scheme for production, and keep it on while the
  scheme is still under evaluation.

## 10. Phases: training on free horses, production on battle horses

Owner rule: do not spend tokens on the *training* of the protocol — a cheap horse that produces
comparable work keeps the discovery phase free, and the expensive models are plugged in only where
the data says they earn their tokens.

| `rotation.json` key | Meaning |
|---|---|
| `phase` | `training` (discovery) or `production` (battle horses) |
| `free_first` | in `training`, roles in `free_roles` run on the free tier |
| `premium_models` | the expensive pool, ready but not routed to |
| `premium_roles` | role → premium model, applied only when `phase = production` |
| `switch_criteria` | the recorded conditions for flipping the phase |

Switch procedure: (1) ≥3 successful runs per role×model pair in `state/role_runs.jsonl`;
(2) the scheme survived a sprint without regression; (3) outcome metrics exist in
`state/outcomes.jsonl`; (4) an A/B on a small share of sprints (5–10%) shows the premium model
winning on the outcome, not on report size; (5) the owner's explicit word. Then set
`phase = production`, fill `premium_roles`, and keep the shadow A/B on the premium side so the
comparison continues.

## 11. Free-tier capability probe (free, and decisive)

Before moving a role onto the free tier, measure the free model on the smallest real task of that
role — reachability (HTTP 200) is not capability.

```bash
# 1) one bounded task per model, run the model, write the artefact
hermes -p default -z "Напиши <dir>/solution.py с функцией fib(n) ..." \
      --model <free-model> --provider nous
# 2) verify with YOUR test, not with the model's own test
/home/thomas/build/bin/pytest <dir>/check_test.py -q
```

- The verifier must contain a real test function (`def test_...`). Module-level `assert`s are not
  collected by pytest: the run reports "no tests ran" (rc=5) and that is a **harness** failure, not
  a model failure. Re-verify the produced files before blaming the model.
- Measured on the free tier: a correct implementation in ~25 s with the model under test (bounded
  task), and a second run of the same tier hanging past 420 s on the agentic loop. Conclusion:
  the free tier can write code on bounded single-shot tasks and cannot be trusted on open-ended
  agentic ones — cap its attempt (`NOUS_ATTEMPT_TIMEOUT`) and keep it on bounded roles.
- Probe cost is zero, so probe freely: every claim about a free model is worth one bounded run.

## 12. Outcome metrics: the only fitness worth optimising

Proxy metrics (report bytes, artifacts checked, verdict present) are what a model can inflate;
outcome metrics are what the owner feels. At release time append to `state/outcomes.jsonl`:

```json
{"project": "Project1", "slot": "Project1", "released_at": 1795396252.25,
 "time_to_release_s": 43200.0, "completion_pct": 100, "verdict": "ГОРЯЧИЙ",
 "gates": {"a_open_defects": {"ok": true, "count": 0}, "...": {}}}
```

- `time_to_release_s` (slot start → release) and the post-release regression count are the first
  two honest signals; the regression source still has to be wired (a re-run of the released
  project's suite, or the owner's verdict on the released artefact).
- Until that source exists, the ranking from `role_score.py` is **provisional** — say so when
  reporting it, and do not let the scheme be frozen on proxies alone.
- The constitution stays non-evolvable whatever the fitness: the freeze gate, the machine verdict,
  the release criteria and the owner's override. Smarter models optimise whatever is measurable,
  so an evolvable criterion is the one thing that must not exist.
