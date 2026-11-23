# Living Code Conveyor — owner's folder semantics

Authoritative description of the project conveyor. The three folders have fixed roles:

| Folder | Role |
|--------|------|
| `LivingCode/Projects/` | **Queue** of projects waiting to be developed. The next project is taken from here. |
| `LivingCode/Project1..Project4` | **Working slots** of the current development (4 concurrent slots). |
| `LivingCode/CompleteProjects/` | **Released** projects: 100% cold code + final accompanying documentation. |

## Release criteria (all three must hold)

1. `STATE.json.completion_pct == 100` — derived from the `- [x]` / `- [ ]` checkboxes of `PLAN.md`
   by `scripts/generate_state.py` (plan without checkboxes yields `completion_pct = 0`, not a guess).
   `STATE.json.hot_files` must use the same marker/freeze semantics as criterion 2: counting dirty
   git files instead makes `ready_for_publish` permanently false in an active project, and the
   field then says nothing about release readiness.
2. **100% cold code** — no source file may be hot. After a freeze, a file is hot if its first line
   is the marker `# HOT` or its mtime is newer than the freeze stamp
   (`state/freeze/<project>.json`, field `frozen_at`); before any freeze, a file with no marker
   modified inside the cold window (48 h) counts as hot. `scripts/lord_of_code.py` owns the
   stamping and writes the stamp **after** the markers — the reverse order makes every marker
   write look like a post-freeze edit. The marker guard decides which files may carry a marker at
   all: `marker_guard.SAFE_SUFFIXES` must cover the project's code languages (only languages
   where `#` is a line comment; shebang and binary files are refused). A guard that lists only
   documentation suffixes marks no source file at all, and the criterion can then never be met.
3. **Lord's verdict `ГОРЯЧИЙ`** — read from the machine verdict `state/verdicts/<project>.json`
   (`verdict` field), written by the deterministic gate inside `scripts/lord_of_code.py`.
   `reports/lord*.md` prose is a fallback for slots with no machine verdict; prose is never the
   source of truth, because the Lord LLM can write "ГОРЯЧИЙ" regardless of the gate.
   Absence of a verdict is a blocker, never an implicit pass (VERIFICATION CONTRACT).

## Release flow

```
1. Slot passes all three criteria
2. Working folder moves → CompleteProjects/<project>_<YYYYmmdd_HHMMSS>/
3. Final accompanying dossier written inside the release (ФИНАЛЬНОЕ_ДОСЬЕ.md):
   composition, code/doc line counts, structure, tests, verdict, git history, release path
4. The released project is DELETED from Projects/ — the same work is never repeated
5. The freed working slot receives the next queue project:
   the LARGEST by amount of code and documentation (score = code lines + doc lines),
   copied with `cp -a --reflink=auto` (CoW keeps disk usage down)
6. `.queue_source` marker written into the slot; manifest CONVEYOR.json updated
7. `[PROMOTION EVENT]` appended to agents/journal.md
8. If the queue cannot cover the slots, it is refilled from the QUEUE.json catalog by priority
```

Slot→project identity resolution order (a slot may hold a queue project or its own native
project): `.queue_source` marker → `CONVEYOR.json` → `STATE.json["project"]` → folder name.
A slot that holds a native project still releases into `CompleteProjects/`, and simply has no
queue copy to delete.

## Deterministic release chain (what actually fires)

| Stage | Trigger | What decides |
|---|---|---|
| Coder | per-slot cron | the model does the work |
| Auditor | per-slot cron | writes `[TRIGGER_LORD] <project>` into the journal |
| Lord | recurring cron, a few minutes after the coder slots | `scripts/lord_of_code.py --project <from the journal>`: freeze gate → markers → freeze stamp → machine verdict |
| Producer | recurring cron ~20 min after the Lord | `cycle_close.py`: commit, push, release notes, Telegram |
| Release | `LV-promote-check`, hourly | `scripts/conveyor.py run --apply` |

The Lord's wrapper runs the deterministic script **before** the LLM: the script reads the last
`[TRIGGER_LORD]` from the journal, runs the gate and writes the verdict; the LLM only writes the
explanation and cannot override the verdict. Without this, the whole release chain depends on the
model remembering to call the script. A stage registered as `once` at a far-future date never
fires and looks like "nothing to report" — after touching a schedule, read it back and confirm it
is a recurring cron.

Manual end-to-end check — the proof that the protocol works:

```bash
python3 scripts/lord_of_code.py --project <ProjectN> --no-send   # gate → freeze → verdict
python3 scripts/conveyor.py run                                   # dry-run: must print "→ релиз"
python3 scripts/conveyor.py run --apply                           # move + dossier + slot refill
ls -1t ~/LivingCode/CompleteProjects/ | head -3                    # the release must appear
python3 scripts/conveyor.py status                                # released_count grows, slot refilled
```

## Commands

```bash
python3 scripts/conveyor.py scan              # queue ranking, slots, blockers, released history
python3 scripts/conveyor.py run [--apply]     # conveyor run (dry-run by default)
python3 scripts/conveyor.py claim Project1 superguard --apply   # manually put a queue project into a slot
python3 scripts/conveyor.py status            # manifest dump
```

The hourly `LV-promote-check` cron runs `run --apply` through a small runner script in the
profile's scripts directory. Keep `run` idempotent: a second run must not release the same slot twice.

## Disk safety

Queue projects can be multi-gigabyte. Copy with `cp -a --reflink=auto`, skip projects above the
copy limit, and require free space above a safety floor before filling a slot. Report what was
skipped instead of silently truncating the queue.

## Verification

`scripts/test_conveyor.py` runs the whole scheme on a temporary tree (root overridable through
`LIVING_CODE_ROOT`) and asserts: release creates the release folder with source and dossier,
the released project leaves the queue, other queue entries survive, the freed slot is refilled
with the largest remaining project, a second run does not duplicate the release, the manifest and
the journal marker exist.

## Pitfalls

- **Do not infer slot↔queue mapping from file names or git roots.** Working folders are separate
  repositories; a Jaccard match over file names scores near zero and picking the "best" match
  binds the wrong project. Use the explicit marker/manifest, and let the owner claim mappings.
- **Do not release on `completion_pct` alone.** Half-finished projects with 100% checkboxes still
  carry hot files and an unpassed gate; the three criteria are conjunctive.
- **Do not delete a queue entry before the release exists.** Move first, then delete the queue
  copy, then refill the slot — otherwise a crash between steps loses the project entirely.
- **Never fabricate readiness.** A missing report, verdict or STATE.json is a blocker to report,
  not a value to assume.
