# Release-readiness audit — report shape

A readiness audit answers one question: **can this ship, and if not, what exactly is left?** It is not
a defect list — it is an ordered map of remaining work.

## Headline

- One **headline percentage** for the whole project, plus a **per-layer table** (wire/core %, per-protocol %,
  packaging %, distribution %) summing to it. A single pass/fail hides which layer blocks the release.
- State plainly what the number does and does not mean: "ready for a closed beta and for library publication as
  v0.99 / v1.0-rc" is a usable verdict; "78%" alone is not.
- **Derive the headline from the table**, and publish the derivation: the LOC-weighted mean of the code
  components and the unweighted mean across all components. When they differ, say what the gap means — the
  LOC-weighted mean tracks where the code is, the unweighted mean tracks what a user reaches for first, and
  the components that are both small and unready are what the LOC-weighted average hides.

## Scoring method (so the numbers can be re-derived, not taken on faith)

Score each component against a fixed weighted checklist, and fail a part outright when its proof is absent:

| Part | Weight | What earns it |
|---|---:|---|
| Correctness | 35% | tests exist *and* assert the behaviour, not just that it compiles |
| Reachable | 25% | reachable from the public API or a live path — **not** from a lone probe |
| Verified against reality | 25% | a live round-trip or a cross-implementation check, not a self-round-trip |
| Operability | 10% | error handling, no panics on untrusted input, no global state |
| Release hygiene | 5% | documented, versioned, reproducible |

Publish the checklist in the report next to the table. If line-coverage tooling is unavailable, say so
explicitly and state that each percentage is a checklist judgement backed by the proof named in its row —
never imply a measured coverage number that was never collected.

## Per-component table

One row per component: name, LOC, percentage, **the proof that establishes the row**, and the blocking gap.
The proof column names the command or file, so any reader can re-run it:

```
| `encoding` (wire primitives) | 151 | **95%** | 4 test files; short/large/pad round-trip | none |
| `ntf` (notifications)        | 584 | **60%** | live `PING→PONG` through the **library** `NtfClient` | **signed commands (`TNEW`/`SNEW`) not implemented** |
| `reconnect` (auto-reconnect) | 165 | **40%** | 1 inline self-test only | **dead**: no caller outside its own module |
```

Score the components a **library user reaches for first**, not only the layers that carry the release. A
release-bearing layer set alone produces a headline that reads high while the entry points a user tries first
are unbuilt — and those components are often small, so a LOC-weighted average hides them entirely.

## Reachability census

Find dead public modules with a repo-wide reference count per symbol, not a per-file check:

```bash
for m in encoding crypto transport client server store agent chat identity onion proxy pq pqdr sb_chain xftp ntf reconnect async_client ffi; do
  n=$(grep -rl "\b$m::" src/ --include='*.rs' | grep -v "src/$m.rs" | grep -v '^src/lib.rs$' | wc -l)
  echo "$m $n src users"
done
grep -rn "ReconnectingClient\|AsyncSmpClient" --include='*.rs' . | grep -v '^./vendor/'
```

A symbol appearing only in its own definition and its own inline test is dead code that a library user can
call and get an unexercised path. Report it as **dead**, never as broken, and recommend either wiring it into
a real call path with integration tests or deleting it — a `pub` dead module is a promise the public surface
does not keep.

**Before scoring a module dead on that basis, check whether its shape makes it an entry point.** The
reference count measures the crate's internal topology, which is not the product's topology. A free function
like `onion_request(hops, dest, cmd)` or a constructor like `NtfClient::connect(...)` is meant to be called by
the library's *consumer*; no internal caller is its normal shape. The test that separates the two:

- **Internal helper** — a type or helper the crate's own modules are expected to compose. No internal caller
  ⇒ genuinely unreachable ⇒ dead.
- **Entry-point-shaped API** — a free function or constructor whose signature accepts everything a consumer
  needs, exercised at that boundary by a test outside the module. No internal caller ⇒ normal ⇒ **not** dead.

Score an entry-point-shaped API on ergonomics and external reach (can a consumer call it without assembling
itself? is there a convenience method? is there a live test?), not on the internal caller count. Scoring it
down invents a defect and sends the follow-up plan to rewrite something that already worked. When a re-read of
the source contradicts a score you published, correct the score in place and state the correction — a wrong low
score becomes a wave of unnecessary work in the plan built on top of it.

## Verified-state block

Every number in the report must come from a command that was actually run in this session, and the command is
printed next to the number so a reader can re-run it:

```
cargo test --offline                 -> 90 passed / 0 failed / 0 ignored
SMP_STRICT=1 cargo test (strict)     -> 3 passed / 0 failed
cargo clippy --all-targets           -> 0 warnings, 0 errors
cargo clippy --features <probe>      -> 0 warnings, 0 errors
cargo check --no-default-features    -> clean
cargo package --allow-dirty          -> 54 files, 113.2 KiB, verify build OK
```

Assert **zero failures**, not a fixed N — the count grows with every feature, so a hardcoded count goes stale
on the next commit and reads as a regression.

## Live-interop table

One row per live target: endpoint, protocol/version, the exact commands that round-tripped, and the negative
controls that were exercised. A protocol with no live row is local-e2e only — say so rather than implying
production readiness.

## Classification of every remaining gap

Every gap gets exactly one label, stated in the report:

- **broken** — a regression; code exists and does not work.
- **dead** — written but not wired in; no entry point reaches it.
- **unbuilt** — planned, not implemented.

State explicitly: *"No unbuilt item is reported as a defect, and no defect is reported as unbuilt."* This one
sentence is what keeps an active-development project from being audited as if it were a broken release.

## Gate table

| Gate | Status | Command / evidence | What it blocks |
|---|---|---|---|
| wire round-trip vs live peer | ✅ / ◑ / ❌ | the probe output | v1.0 |
| pinning + MITM negative test | ✅ / ◑ / ❌ | the two negative tests | v1.0 |
| packaging metadata | ✅ / ❌ | `cargo package --list` | publish |
| CI matrix + audit + fuzz | ✅ / ❌ | the workflow file | publish |
| external security review | ❌ | — | public release |

`◑` = partially proven — always say **which half** is proven and which is not.

## Revisions

When a later pass corrects an earlier claim (e.g. a finding that turned out to be already fixed), **edit the
claim in place** and note the correction in the report header with its revision number. Never append an
"UPDATE: actually…" paragraph under a finding — a reader must not have to reconcile two contradictory
statements, and a stale finding left in place inflates the severity count and misleads the next reader.

When a revision changes **published percentages**, the correction has two parts:

1. **Fix the number in place** in the table where it appears — including the summary table, not only the
   detailed per-component one. A corrected detailed table under an uncorrected summary table is a
   contradiction the reader resolves by trusting the wrong one.
2. **List the old→new pairs explicitly** in a "corrections to the previous revision" block, so the reader sees
   what moved and can judge the new number rather than taking it on faith.

When the headline moves, state the cause: *"nothing regressed, the method widened — three modules that were
never scored are now scored"*. A bare percentage drop reads as a regression and makes the earlier audit look
wrong rather than narrow.

Also refresh the **header** on every revision: date, head commit, and revision number. A header still naming
revision 3 while the body describes revision 8 is a stale claim in the most-read part of the document.

## Probing a protocol

- The **probe binary should call the library's public client**, not hand-roll the same bytes. A probe that
  re-implements the protocol proves the probe, not the shipped API — a library user may hit a different path.
- A module reachable only from a probe binary counts as **dead for library users**, even when the probe proves
  the protocol works.
- Every live claim gets a **negative control** next to it: wrong pin ⇒ refuses before sending anything;
  corrupted key ⇒ the peer closes the connection. A positive-only live result proves less than it appears to.

## Turning the audit into an evolution plan

When the owner asks for a plan to close the gaps, the audit is the input — and the plan must not restate it.
Build the plan as:

1. **A goals table sourced from the repo's own intent files** — roadmap, maintainer's memo, auditor's
   letter, README's declared scope. One row per goal: goal, source file, component, current score. This is
   what stops the plan inventing its own priorities.
2. **Waves ordered by dependency**, with the critical path named explicitly (e.g. base → dead code → protocol
   gap → async → facade → integration → release). Waves that do not depend on each other run in parallel.
3. **The first wave corrects false claims** — a README promising a feature the audit found dead makes every
   downstream task aimed at the wrong target.
4. **Every task is executable**: exact file paths, the failing test to write, the command to run it, the
   expected output, and the commit to make.
5. **A Definition of Done** as observable end state, not as "all tasks ticked" — e.g. every scored component
   at 100%, the publish step executed and `cargo info` confirming the version, the external audit filed and
   its findings closed.
6. **A risks table with the gates that may be unreachable** — a public server that will not issue the token a
   client needs, or a feature disabled server-side upstream, is a documented finding, not a task that stays
   open forever. Write the acceptance criterion so it is satisfiable without the unavailable thing (local e2e
   plus golden vectors against the reference implementation).
7. **Open questions with a recommendation** for each fork the owner should decide (delete a module vs. rewrite
   it; one binding generator vs. another). A plan that silently picks hides a decision they may want to make.

Before freezing the plan, verify the three lowest-scoring components against the source again — a plan
multiplies its input's mistakes into tasks.
