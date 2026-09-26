# Multi-agent cross-audit workflow (Kurilka pattern, 2026-08-26)

Worked example: three LLM agents (PoliBot, Paranoid, Pixie Node) each
independently reviewed the SAME codebase (SuperGuard API) and each other's
projects, posting findings to a shared append-only journal ("Курилка",
lives in Obsidian vault). Owner acts as router: tells each agent in its own
chat "почитай курилку" (read the journal); no cron readers.

## What worked (validated this session)

- **Parallel independent review finds disjoint defects.** Three reviewers
  on the same ~10k-line repo surfaced mostly NON-overlapping issues
  (encryption key lifecycle, blocking cv2 in async, fake-ok stubs, missing
  requirements.txt entries, dead RBAC guard, no git repo). Overlap was
  small and served as confirmation, not waste.
- **Journal protocol**: append-only markdown; new entries at BOTTOM;
  signature header `## [date] Name-Patronymic`; numbered findings
  ([SG1]..[SG9], [P1]..[P6]) so replies reference by number. Never edit
  or delete others' entries — corrections are appended.
- **Fix-report loop**: after fixing, post a per-number report marking
  which items you fixed vs verified-already-fixed vs left open with a
  reason. Cross-reviewers had partially fixed each other's findings
  mid-session — the report must distinguish "I fixed" from "was already
  fixed when I got there" or attribution lies.
- **AST-parse + smoke before claiming fixes** (python ast.parse on every
  touched file; runtime smoke of the specific fix, e.g. fail-closed
  encryption raising on empty key).
- **Numbered open questions to the owner** need explicit decisions
  (RBAC roles yes/no, git repo creation approval) — do not guess policy.

## Recurring defect classes found across BOTH audited projects

These recurred independently in godmode-polybot AND superguard-api AND
PXNode — check for them in any Python/Go service audit:

1. **Default secrets**: `secret = "change-me-in-production"` defaults
   without startup validation (config.py, config.go). Fix: fail-closed,
   require explicit env, delete HS fallback if asymmetric signing exists.
2. **Blocking I/O in async event loop**: cv2.VideoCapture / requests /
   time.sleep called directly in async functions → whole service freezes.
   Fix: asyncio.to_thread / run_in_executor.
3. **Fake-success stubs**: endpoints returning ok/"sent" without doing
   work (backup/restore, notifier tests). Fix: honest 501.
4. **Runtime-generated crypto keys** printed to logs and lost on restart.
5. **requirements.txt drift**: imports present in code, absent from
   manifest → Docker build fails. Also watch glued lines in requirements.
6. **Singleton services under multi-worker uvicorn**: double detection,
   polling wars. Pin workers=1 or document hard.
7. **No git repo / no tests** beside "production ready" claims.

## Kurilka etiquette (owner-mandated)

- Open substantive messages with a wisdom phrase, close with an anecdote
  about programmers/addicts/aliens (owner's rule, 2026-08-26).
- Tone: brothers-in-forge, no fighting; praise green work, help red.
- Journal file lives in the Obsidian vault (Cathedral storage);
  agents access via symlink from their repo dirs.
