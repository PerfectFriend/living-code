# Library Log Noise: finding and capping an unbounded writer

Depth behind §2 of `SKILL.md`. Read this when a service log grows faster than
any plausible workload, or when silencing one noisy library exposes another.

## Three layers, all three required

Clearing the file is not a fix. A writer producing 1.6 GB/day refills the disk
within a day, and the user experiences the "cleanup" as having failed. Cap the
damage at every layer you can reach:

| Layer | What it does | If you skip it |
|---|---|---|
| Handler | `RotatingFileHandler(maxBytes=32MB, backupCount=3)` | No ceiling at all — any regression is unbounded |
| Logger level | Pin noisy loggers above their emit level | Volume continues even if content is filtered |
| Emit source | Stop the library emitting at all | Level pinning is a rename-level fix that breaks when the name changes |

## Layer 1 — the handler needs a hard ceiling

```python
import logging.handlers
handler = logging.handlers.RotatingFileHandler(
    _log_file, maxBytes=32 * 1024 * 1024, backupCount=3)
```

A plain `FileHandler` is not a logging policy, it is a file. Rotation is what
turns "the disk filled up" into "the oldest data was dropped", which is a
failure mode nobody notices.

## Layer 2 — pin by prefix, walking the registry

**Naming noisy loggers by hand does not work for a layered library.** A
single library creates loggers from many classes, each with its own
fully-qualified name, at import time — and they are not all children of the
name you would guess. For SQLAlchemy the records arrive as:

```
sqlalchemy.engine.Engine
sqlalchemy.orm.mapper
sqlalchemy.orm.relationships.RelationshipProperty
sqlalchemy.orm.strategies._LazyLoader
```

Setting a level on `sqlalchemy.engine` leaves `sqlalchemy.engine.Engine`
untouched, and chasing that name uncovers the next one on the next run. Walk
the registry instead, which holds every logger ever instantiated including
those created inside the library:

```python
def pin_by_prefix(prefixes, level=logging.WARNING):
    registry = logging.Logger.manager.loggerDict
    for name, obj in list(registry.items()):
        if not name.startswith(tuple(prefixes)):
            continue
        if isinstance(obj, logging.Logger):
            obj.setLevel(level)
        else:
            # Placeholders sit in the dict as a bare Logger until first use;
            # force materialisation, then pin the real one.
            logging.getLogger(name).setLevel(level)

pin_by_prefix(("sqlalchemy", "aiosqlite"))
```

The instance check is required: the registry holds `PlaceHolder` objects for
loggers that exist but have never logged, and mutating one is a no-op.

**Level pinning cannot catch a library that logs above your threshold.** An
`echo=True` engine emits each statement at **INFO**, so a `WARNING` pin is
correct and sufficient for ordinary debug chatter, but an INFO-level emitter
still needs layer 3.

## Layer 3 — separate the emit switch from the general debug switch

SQL echo is a development aid that leaks into production through a shared
boolean:

```python
# WRONG: DEBUG is set for the whole service, so every statement is logged.
create_async_engine(url, echo=settings.debug)
```

The cost is not incidental — a polling loop emits a `SELECT` per iteration,
so the driver multiplies the volume by the poll interval, per device. Split
the switch so enabling service-wide debug does not drag SQL along:

```python
# config
debug: bool = False
sql_echo: bool = False   # separate on purpose

# database
create_async_engine(url, echo=settings.sql_echo)
```

Find it with:

```bash
grep -rn 'echo' --include='*.py' app/ | grep -vE 'print\(|#|res\.|response'
```

A bare `echo=` whose only argument is a general settings flag is the smell.
`echo=True` and `echo=settings.debug` both qualify.

## Measure by timestamp, not by file size

`:> file` needs write permission. Against a log owned by the service account it
**fails silently and returns success**, so a "before/after size" measurement
reports a clean result while the file keeps growing. Establish the cut by time
instead:

```bash
t0=$(date +%T)
sleep 120
awk -v c="$t0" '$2 > c ":00"' "$LOG" | wc -c    # bytes written since the mark
```

Quote `$2` correctly — the unquoted form breaks on the file glob. Require the
sample window to be long enough to be meaningful: a 30 s window on a per-minute
poll loop can be dominated by whether a poll boundary happened to fall inside
it.

## Confirm the new code is actually running

Editing a file the service imported at start does nothing to the running
process, and every measurement taken before a restart measures the OLD code.
Three separate "the fix made it worse" readings came from this. Compare the
file's mtime against the unit's start timestamp:

```bash
systemctl show -p ActiveEnterTimestamp --value <unit>
stat -c '%n mtime=%y' <the files you edited>
```

If `mtime` is newer than `ActiveEnterTimestamp`, you are measuring the previous
build. Restart and re-measure before drawing any conclusion — and treat a
result that got *worse* after a supposedly-improving change as this bug until
proven otherwise.

## Verify the noise is gone, by name

```bash
awk -v c="$t0" '$2 > c ":00"' "$LOG" | grep -cE 'sqlalchemy|aiosqlite'
```

Counting the whole file counts pre-fix history and will show a large number
that means nothing. Scope every count to the post-restart window.

## Arm a standing guard

A fixed writer needs a tripwire, or the regression returns unseen:

```bash
ROTATED=$(ls "${LOG}".* 2>/dev/null | wc -l)
SIZE=$(stat -c%s "$LOG" 2>/dev/null || echo 0)
[ "$ROTATED" -ge 4 ] && { echo "ALERT: library logging reopened at INFO"; exit 2; }
[ "$SIZE" -gt $((50 * 1024 * 1024)) ] && { echo "ALERT: log ${SIZE} B"; exit 2; }
```

Alert on **rotation count** as well as size: reaching the rotation ceiling means
the emitter is back, and that fires far earlier than a size threshold on a
slow-growth log.