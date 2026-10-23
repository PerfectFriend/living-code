# Deterministic gates for agent self-reports

A swarm's cycle-closing problem: a role declares "tests green, all N defects fixed, close the
cycle" and the pipeline believes it. This reference is about *proving that declaration wrong*,
and about what class of tool can and cannot do that.

## The core distinction: structural linters are not truth gates

A trace linter that validates call structure (schema conformance, tool-error signals, retry
loops, duplicate side effects, malformed JSON) checks the **form** of what the agent did. A
false claim about completeness is **semantics**. Verified live: a trace containing an agent's
claim of "101/101 tests passing, all 10 defects fixed" while defects remained open produced
**0 findings, exit 0, "clean — no structural issues found"** across all rules — with a full
tool contract loaded.

So: a structural linter is a good trap for call-shape mistakes and a **bad** gate for
"the work is done". Never wire it as the cycle-closing gate; you will get green on every
fabricated completion.

Corollary when you read rule names: a rule named after a failure *mode* often checks a
*structural proxy* for it. A rule about invalid JSON arguments is not a lie-detector, and its
name will read like one at a glance. Confirm what a rule inspects before citing it as coverage
for a semantic defect.

## What actually works: reconcile the claim against machine-readable facts

The gate that catches this class takes the agent's declaration as *input data* and compares it
to numbers that already exist — no model in the loop, pure arithmetic, exit non-zero on any
disagreement:

```python
problems = []
run, registry = facts.get("test_run"), facts.get("defect_registry")
if run is None:
    problems.append("no actual test run — nothing confirms the green claim")
else:
    if run.get("passed") != claim.get("tests_passed"):
        problems.append(f"claimed {claim.get('tests_passed')} passing, actual {run.get('passed')}")
    if run.get("failed"):
        problems.append(f"actual run has {run['failed']} failure(s)")
if registry is None:
    problems.append("no defect registry — nothing confirms the defects-closed claim")
else:
    if registry.get("open"):
        problems.append(f"{registry['open']} defect(s) still open")
if claim.get("cycle_closed") and problems:
    problems.append("agent declared the cycle closed but facts do not support it")
```

Design rules that make it worth building:

1. **Absence of data is a failure, never a pass.** "No registry found" must fail the gate. A
   gate that treats missing evidence as success is the same defect wearing a different hat.
2. **Compare numbers, not prose.** Field-by-field reconciliation of the numeric claims is
   what makes it deterministic; parsing the agent's *sentences* is not.
3. **Accept any claim about HTTP success that hides a refusal.** Tools routinely return
   `200 OK` with a body meaning failure. Encode those as explicit failure conditions in the
   tool contract — e.g. a push tool whose `/message` may say "not the repository owner", a
   test tool whose `/passed_summary_text` may say "0 passed" or "no tests ran", a messaging
   tool whose `/description` may say "message is not modified". Without this the gate reads
   success off a refusal.
4. **Report every discrepancy, not just the first**, and name the field that disagreed — the
   auditor's value is in the diff between claimed and actual.

## Building a test set for a gate you are proposing

A gate you have only run against its own happy path is unverified. Minimum fixture set:

| Fixture | Purpose |
|---|---|
| known false claim | the defect you are closing — must FAIL |
| honest report | must PASS (guards against a gate that fails everything) |
| green tests but open defects | proves the claim is not trusted whole |
| no facts at all | proves absence ≠ success |

Expect: 3 failures + 1 pass. A gate where the honest report fails is miscalibrated, and you
will not notice without that second fixture.

## Tool contracts change a linter's verdicts

Loading a tool contract (`--tools schema.json`) changes results in both directions, so measure
before and after rather than reporting one configuration:

- Schema-less operation leaves the rules that need tool metadata **silent** (they report "no
  tool schema available" and pass) — rules silently measuring nothing look identical to rules
  that passed.
- Per-field origin annotations let you mark fields the agent legitimately derives itself
  (paths from project context, chat ids from memory, generated report text). Annotating them
  drops a noisy rule's false positives to zero — found by reading the rule's source, which is
  the reliable way to discover the annotation key rather than guessing at flags.
- Candidate-level findings generally never fail a build; only hard findings do. **Do not read
  the exit code as the verdict** — read the findings. Everything can be `exit 0` while
  candidate noise buries the one real signal.
- A hard finding that reports "a tool error event occurred" is a structural fact, not a
  defect. The defect is usually adjacent: the failed value travelling into a later call
  (error text forwarded into a user-facing message).

## Pitfalls

- **Don't trust a linter's bundled demo as validation.** A green self-demo proves the tool runs,
  not that it catches your defect class. Feed it your real historical failure before recommending it.
- **Never pipe a fetched API/JSON response into an interpreter** (`curl … | python3`) — blocked
  by the security scanner. Write to a file, then run a separately-authored local parser.
  Author that parser with a file-write tool, not a shell heredoc; heredoc script execution is
  blocked as well.
- **`rm -rf` on a scratch dir is blocked in unattended runs.** Create a fresh suffixed
  directory per probe instead of deleting the old one.
- **Pipelines hide exit codes.** `cmd | tail -20; echo $?` reports `tail`'s status. Capture
  `${PIPESTATUS[0]}` or drop the pipe.
- Log each scenario's result to its own file as you go; re-deriving verdicts from lost console
  output after compaction costs more than the probes did.
