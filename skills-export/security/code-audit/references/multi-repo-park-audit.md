# Multi-Repo Park Audit — Divergence Detection Across a Project "Park"

Use when the user asks for a cross-cutting audit of MULTIPLE related codebases
("парк проектов", "обойди все проекты", "пройдись по кругу"). Different from
single-repo deep audit — the goal is a top-signal DIFF MATRIX, not per-file findings.

## Pattern (validated 2026-08-27 across PXNode / SuperGuard / PolyBot / MatrixX / ParanoidStack)

### 1. Census fast (single pass, ~30 sec total)

```bash
for dir in /path/to/project1 /path/to/project2 ...; do
  echo "=== $dir ==="
  find $dir -name '*.go' -o -name '*.kt' -o -name '*.py' 2>/dev/null | wc -l
  find $dir -name '*.go' -o -name '*.kt' -o -name '*.py' 2>/dev/null | \
    xargs wc -l 2>/dev/null | tail -1
done
```

This gives LOC + file-count matrix. The project carrying 60%+ of the LOC is
the heaviest weight and the first candidate for refactoring attention.

### 2. Live vs Dev divergence (the killer question for forked trees)

If the user has BOTH a "live production" copy AND a "dev working" copy:

```bash
diff -rq /path/to/live/internal /path/to/dev/internal 2>/dev/null | \
  awk '/^Files/{a++} /Only in \/path\/to\/live/{l++} /Only in \/path\/to\/dev/{d++}
       END{print "differ:",a," only-live:",l," only-dev:",d}'
```

Then `diff -rq ... | grep <specific feature names>` to see WHICH subsystems
live only on one side. **This is the #1 risk in a park** — a binary built
from the wrong tree silently drops features the live one had. PXNode lesson:
XAudit/PXNode lacked `internal/vpnchain/` and `internal/audit/`, so a build
from XAudit would silently kill the production VPN chain.

Per-project rule locked in memory: **always compare candidate build target
against LIVE before installing**, e.g. `strings new.bin | grep -c chain.json`
vs the currently-running binary.

### 3. Hardcoded path sweep (per-language patterns)

```bash
# Go
grep -rIn '"/home/[^"]*"' --include='*.go' <path>
# Kotlin/Android
grep -rIn '"/data/data\|"/sdcard\|"/storage' --include='*.kt' <path>
# Python
grep -rIn '"/home/\|/Users/' --include='*.py' <path>
```

Hardcoded paths in mobile/transport code mean "compiles but won't run on
target platform". Recommend an injectable interface (PlatformPaths) instead
of constants.

### 4. Permission manifest census (Android projects)

```bash
find <path> -name AndroidManifest.xml -exec \
  sh -c 'echo "=== {} ==="; grep -oP "android\.permission\.[A-Z_]+" {}' \;
```

Cross-tabulate which apps request which dangerous permissions
(RECORD_AUDIO, CAMERA, FINE_LOCATION, BIND_VPN_SERVICE, ...). Each one is
an audit surface. For Paranoid-class projects: zero telemetry libraries
(Firebase, Crashlytics, AppFlyer) confirmed by empty grep is a **positive
finding** — call it out.

### 5. Stub/impl gap (per-language)

```bash
# Python
grep -rIn "NotImplementedError\|@abstractmethod" --include='*.py' <path> | grep -v '\.venv'
# Kotlin
grep -rIn 'TODO()\|= TODO(' --include='*.kt' <path>
# Go
grep -rIn 'panic("not implemented")\|// TODO: implement' --include='*.go' <path>
```

Exclude `.venv`, `node_modules`, `build/` — virtualenvs pollute the count.

### 6. Comment density (rough, per language)

```bash
# Kotlin
find <path> -name '*.kt' -exec cat {} + | \
  awk '/^\s*(\/\/|\*|\/\*)/{c++} NF{t++} END{printf "%.1f%%\n",100*c/t}'
```

Low density (<3%) on a project with new contributors → flag for
public-symbol docstrings only (don't lecture on every private).

## Report shape that works

Per-module card with: file count, LOC, top-3 risks, **proposed fix** (not
just complaint). End with a "shared patterns from top coders" section
(Carmack on focus, Pike on interfaces, Fowler on long files, security
school on permissions = noise). Owner appreciates named sources.

## Pitfalls logged in this session

- **Empty subdirs** (`audit/`, `island/`) — sometimes intentional placeholders
  for future phases. Don't recommend deletion; recommend `.gitkeep` +
  one-line description so the intent is recorded.
- **Duplicate keyboard files** across modules — one extends the framework
  class (InputMethodService) and one is a plain Composable. The legacy one
  is the one that doesn't extend the platform class. Don't merge in the
  same audit pass — flag for owner decision.
- **Don't repair or patch anything during the audit** when the user said
  "сам ничего не исправляй". Journal-style reporting (Курилка) carries
  questions + proposed solutions; the actual edit happens only after the
  addressed node confirms.
