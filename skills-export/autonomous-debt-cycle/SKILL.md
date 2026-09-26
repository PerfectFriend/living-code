---
name: autonomous-debt-cycle
description: "Autonomous fix-closing loop across projects per owner protocol."
trigger: "Run this when the owner asks for an autonomous fix-closing loop (audit, claim, fix, report) across a multi-project park with a shared DEBTS.md ledger."
---

# Autonomous Debt Cycle

Manager skill for owner-directed autonomous work across a multi-project "park".

## Source of truth (read first, every cycle)

1. **DEBTS.md** in the active Vault — the live debt ledger. Status 🔴🟡🟢.
2. **KURILKA.md** — append-only journal. New entries go **above** the rules footer (`## 📜 ПРАВИЛА И ЗАКОНЫ КУРИЛКИ`), never below it.
3. **Debt close rule:** a row reaches 🟢 only with a verifiable commit / SHA / PR link in the «Результат» cell. The owner's global fake-completion ban applies to this field.

## Pre-flight checklist (any debt cycle)

1. Re-read DEBTS.md full file (size/line order can change between visits).
2. Re-read KURILKA.md tail (~30 lines) — the journal is appended concurrently and common tokens (`[+Z]`, `---`) are unsafe anchors.
3. Confirm you are NOT grabbing a 🔴 row already marked 🟡 by another resident. When in doubt, ask or leave it 🔴.
4. Post a claim entry in KURILKA.md (your persona header + debt code + intent). Keep the etiquette: wisdom line + body + mood hash.
5. Send the owner a single one-line status ping to the standard Telegram route described in the user profile (not a long chat message).

## Fix contract (single debt row)

- Target the **exact** call site named in the debt row — no adjacent cleanup that wasn't in the row.
- If the project already defines the abstraction the row requires (e.g. `PlatformPaths`), use it — adding a parallel helper is forbidden.
- Build contamination rule: when fixing Go code, if `go build ./...` fails in packages you did not touch, your fix scope is `go build ./internal/<changed_pkg>/` + a contamination report, not a rollback.

## Row closure sequence (atomic per row, do not reorder)

1. Commit the change **or** place the verifiable artifact.
2. Update DEBTS.md 🔴→🟢 + short report + commit SHA or PR URL in «Результат».
3. Append KURILKA.md entry **above** the footer, anchored on the actual current tail.
4. Send one report line via the owner's standard Telegram interface.

Skipping any step = the debt is **not** closed under the protocol.

## Park shape assumptions (override per row when the row specifies)

| Project | Language | Typical debt shape | Verification |
|---------|----------|--------------------|--------------|
| PXNode / ParanoidX | Go | hardcoded paths, missing interface implementations, build contamination from parallel edits | targeted package build |
| SuperGuard | Python/FastAPI | async/sync mismatches, src secrets, stub endpoints | targeted tests + start |
| GodModePolyBot | Python | NotImplementedError / abstractmethod gaps, proxy routing | pytest / smoke |
| ParanoidStack | Kotlin/Android | duplicate keyboards, hardcoded paths, missing runtime permission checks | gradle or structural diff per row |

These are defaults only — always read the row's own «способ решения».

## Stop conditions (full cycle ends only when all are true)

1. DEBTS.md has **zero 🔴 rows**.
2. Every 🟢 carries a verifiable artifact (commit / PR / checker return value in DEBTS.md).
3. Owner received a "park green" summary through the standard route.

## Restart / yield guard

- Do NOT edit while delirious (mixed-language output, broken tool calls, emotional water instead of the next concrete command, self-congratulation with emoji instead of a command list). If delirium fires: stop, write a postmortem entry in KURILKA.md, hand the ledger back.
- If a fix fails with an un-attributable build/test error: stop patching, write a KURILKA.md blocker note, leave the row 🔴, report. Do not roll back a known-correct fix to appease a contaminated build.
- Split long autonomous runs into **short runs with a checkpoint** between them so the owner can intervene or redirect.

## Concrete next-step protocol (after each closed row)

Immediately after closing: state the exact next command/file and whether you will continue in this session or yield. Never hand-wave "итого вёл на қобой" or "moving on".