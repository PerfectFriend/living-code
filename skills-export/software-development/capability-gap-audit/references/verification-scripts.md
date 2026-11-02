# Verification scripts

Copy-paste probes behind the rules in SKILL.md. Adjust paths per project.
Every count these produce is a *candidate* list — hand-check entries before
reporting a number.

## 1. Capability cross-check (offered vs dispatched)

```bash
# What the UI/bot offers
grep -ohE "notifier_type_[a-z]+" bot.py ui.tsx | sort -u
# What the server actually dispatches
grep -rn "if .*\.type ==\|if .*\.type\.value ==" server/ | head
```
Anything offered with no dispatch is a control that collects a dead value.

## 2. Dead-router scan (three parse forms, use all)

```python
import re, pathlib
src = pathlib.Path("bot.py").read_text()
exact, prefixes, tuples_ = set(), set(), set()
for line in src.splitlines():
    if m := re.search(r'(?:el)?if data == f?"([^"{]+)"', line): exact.add(m.group(1))
    if m := re.search(r'data\.startswith\(f?"([^"{]+)"', line): prefixes.add(m.group(1))
    if m := re.search(r'elif data in \(([^)]+)\)', line):
        tuples_ |= set(re.findall(r'"([^"]+)"', m.group(1)))
emitted = set()
for line in src.splitlines():
    if m := re.search(r'callback_data=f?"([^"]+)"', line):
        v = m.group(1); emitted.add(v.split("{")[0] if "{" in v else v)
def routed(v): return v in exact or v in tuples_ or any(v.startswith(p) for p in prefixes)
dead = sorted(v for v in emitted if not routed(v))
```
Pitfall: a first version of this that matched only `==` reported 21 dead
buttons where 3 were real. Also beware catastrophic backtracking — a
`re.search` with a nested `(?:.*?\n){0,N}` over a large file can hang for
minutes. Prefer line-by-line regex over multi-line spans.

## 3. Arity drift

```bash
grep -n "def build_x(self)" f.py            # declared params
grep -c "build_x(state\." f.py              # call sites passing an arg
```
Non-zero on the second with no matching param = `TypeError` at render time.

## 4. Declaration-vs-use

```bash
grep -oE 'state\.[a-z_]+ = "[a-z_]+"' f.py | sort -u > /tmp/set
grep -oE 'state\.[a-z_]+ == "[a-z_]+"' f.py | sort -u > /tmp/read
comm -23 /tmp/set /tmp/read
```

## 5. Manifest drift

```bash
grep -n 'bcrypt\|opencv' requirements.txt pyproject.toml
```
Two files describing one project drift silently. Also confirm test deps are
reachable from the documented install — deps only in `pyproject.toml
[dependency-groups]` mean a plain `pip install -r requirements.txt` produces
an env with no test runner.

## 6. Install-path proof

```bash
uv venv .venv --python 3.12
uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/python -c "import app.main; print(len(app.main.app.openapi()['paths']))"
```
Use `.venv`, never `/tmp` — a `/tmp` venv gets wiped mid-task and the loss is
silent. The OpenAPI path count is the cheapest proof the app actually imports.

## 7. Secret in response

```bash
# credential read back out, not just stored
grep -rn "decrypt_dict" api/ | grep -v internal
# does the response model echo the whole config?
grep -n "config: Dict" schemas.py
```
`decrypt_dict` on a path that returns a response model hands the plaintext to
the client. Internal decrypt sites (device calls) are fine.

## 8. Proving a test bites

Temporarily break one handler, run the test, confirm it fails, restore,
confirm it passes. A test never observed failing is not evidence. On one
project this caught three real bugs behind a fully green suite.

## 9. Unbound per-handler state (AST)

Flags handlers that read a session-state object without calling the getter
that binds it. Each one raises `NameError` on first use, so the control looks
correct until a real user presses it.

```python
import ast, pathlib
tree = ast.parse(pathlib.Path("bot.py").read_text())
STATE = "state"           # rename to the per-session object
offenders = []
for fn in ast.walk(tree):
    if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
        continue
    bound = {a.arg for a in fn.args.args}
    for n in ast.walk(fn):
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
            bound.add(n.id)
        if isinstance(n, (ast.Import, ast.ImportFrom)):
            for al in n.names:
                bound.add((al.asname or al.name).split(".")[0])
    reads = [n.lineno for n in ast.walk(fn)
             if isinstance(n, ast.Name) and n.id == STATE
             and isinstance(n.ctx, ast.Load)]
    if reads and STATE not in bound:
        offenders.append((fn.name, reads[:3]))
print(offenders or "clean")
```
Include the import names in `bound` — without that, a function taking the
state as an argument reads as a false positive.

## 10. Duplicate definitions

```bash
grep -n 'def build_.*menu' bot.py
```
Two hits for one builder means the second silently wins and the first is what
a reader trusts. Rename the loser to `*_legacy_unused` rather than deleting it
blind, so the reason it existed is still readable in the diff.

## 11. Test-isolation trap

```bash
.venv/bin/python -m pytest tests/new_file.py -q    # may pass
.venv/bin/python -m pytest tests/ -q               # may fail
```
A test that uses `asyncio.get_event_loop().run_until_complete` from a sync
function shows this signature: `pytest-asyncio` resets the loop between async
tests, so the context manager is a dead loop. Convert to `@pytest.mark.asyncio`
+ `async def`. Always run the full suite before reporting green.

## 12. Status endpoints that report a state nobody can verify

A health / readiness / coverage endpoint that returns a *computed* state has a
failure mode a constant does not: every layer can look correct while the
endpoint reports the wrong thing. It is still "advertised but not implemented"
in the sense that matters.

```bash
# 1. dependency bypass: the endpoint calls get_db() itself, so
#    dependency_overrides never applies and every test measures the
#    developer's real database instead of its own fixture
grep -rn 'async for db in get_db()\|db = await get_db' app/

# 2. a predicate the query above it already guarantees — unreachable
grep -n -B 6 'if not .*\.is_active' app/api/v1/endpoints/*.py

# 3. computed then never passed to the response model, so it serialises
#    as the schema default
grep -n 'sites_armed\|_total =' app/api/v1/endpoints/*.py
```

Rule: **a condition whose predicate is already fixed by the query above it is a
bug, not a placeholder.** An invented predicate standing in for a column that
does not exist yet (`is_active` standing in for `is_armed`) is the worst case —
it silences the gap it was covering, and reads as a working check.

Rule: **when a response model declares a field, trace it both directions** —
where it is set, and where it is read. A field that is only ever declared and
defaulted is a lie the client cannot detect.

**The tell is a fixture value you did not create appearing in the response.**
Read the whole response body when asserting, not only the status field — a test
that asserts `status == "degraded"` passes just as happily against the wrong
database.

Removing a block that owns a body (a wrapper `for`/`if`) also dedents that
body: a sibling loop can end up nested inside the surviving one and silently
under-report. Re-read the whole function after such an edit.

## 13. Introspect the model before writing fixtures

```python
for m in (Camera, Detector, Site):
    print(m.__name__, [c.name for c in m.__table__.columns])
    print('  rel:', [r.key for r in m.__mapper__.relationships])
```

Guessing column names costs a round trip each and the error misleads:
`'rtsp_url' is an invalid keyword argument` reads like a schema bug, not a
guess. Check enum members (`CameraType.rtsp`, not `.ip` — members are usually
lowercase), `nullable=False` columns a fixture leaves unset, and whether the
relationship you assumed exists. Do not infer a model from the name of a field
you wish existed: a detector may belong to a *site* with no `camera_id` at all,
and the "camera" may be a separate grid object that is not linked to it.

## 14. A test directory reporting INTERNALERROR was probably never run

```bash
grep -rn 'sys.exit' tests/            # module-level runner exit
grep -rn '^check(\|^print(' tests/    # hand-rolled runner calls
```

A hand-rolled runner that calls its `check()` helpers at import time and ends
with `sys.exit(1 if FAIL else 0)` aborts pytest's *collection*: the run reports
`Interrupted: 1 error during collection` and **no tests executed at all**. That
reads like a broken suite, not like "this directory was never actually
tested". Strip the runner, keep the `test_*` functions, delete the `check()`
wrapper and the `PASS` counter it referenced.

Two related traps in the same files: a test asserting against a real path on
the author's machine (`C:\...`) tests that machine, not the code — point it at
`tmp_path` and assert on behaviour instead. And a display-dependent library
imported at module top makes the file uncollectable headless — import it lazily
behind a function and stub the accessor, not the module.

## 15. A green suite says nothing about whether the entry point starts

Unit tests import modules; they rarely execute the process entry point. A
server, a desktop binary, a relay, or a CLI can therefore be **100% green and
have never once booted** — and nothing in the test output hints at it.

The tell is that the suite tests *functions* and never the *command*. Prove the
entry point starts, and prove it against the running process rather than by
reading its code:

```bash
timeout 10 node server.ts; echo "EXIT=$?"      # 124 == stayed alive
timeout 10 ./release/linux-unpacked/myapp >/tmp/run.log 2>&1
grep -ciE 'error|exception|fatal' /tmp/run.log
```

Exit **124** is the success signal: `timeout` killed a process that was still
running. Any other code means it died, and the log says why.

For a server, go one step further and prove a real request round-trip. A
listening port only shows the listener bound:

```bash
curl -s -o /dev/null -w '%{http_code}\n' http://localhost:3000/
curl -s -X POST .../register -d '{...}'        # real payload
curl -s '.../peers?requesterId=...'             # read it back
```

**Read the validators before calling a rejection a bug.** An endpoint that
answers `PEER_PARAMS_REQUIRED` for a 6-character id is working correctly when
the rule is 8..64; the test was wrong, not the server. Check the guard first,
then decide which side is at fault — and say so plainly when the code was right
and the probe was not.

### The specific ESM failure worth memorising

A Node ESM entry point that imports with extensionless relative specifiers
(`from './server/security'`) fails at startup with `ERR_MODULE_NOT_FOUND` and
has never run. Neither `tsc` nor `vitest`/`tsx` flags it, because both resolve
the extension for you — so a fully green suite hides it indefinitely.

Two distinct errors follow, in order:

1. **Missing extension.** `ERR_MODULE_NOT_FOUND` on the first relative import.
   Fix with a script, not by hand: the imports are numerous and every new file
   re-breaks the start, so the rule has to live in the build, not in a commit.
2. **Value import of a type.** Once resolution works, the next error is
   `does not provide an export named 'StylePreset'` — in ESM a type has no
   runtime existence, so `import { StylePreset }` must be `import type`.
   Watch for it on every imported symbol that only appears in type position.

Probe the entry point **before** quoting test counts at anyone. "77 tests pass"
and "the relay has never started" are compatible, and saying only the first
misrepresents the project.

## 16. Migrations must be idempotent per column

`create_all` in a lifespan adds missing *tables* and never adds missing
*columns* to an existing one, so a partial state is reachable and a plain
`upgrade()` will fail on a column that is already there. Guard with
`sa.inspect(op.get_bind()).get_columns(...)`.

Verify against **a copy of a real database, not a schema built by `create_all`**
— a fresh one makes any migration look correct. The check worth running:
columns added, row count unchanged, no rows unexpectedly in the new state,
re-run is a no-op, downgrade removes exactly what was added.

A working database created by `create_all` has no `alembic_version` row, so
alembic tries to `CREATE TABLE` over existing ones and fails for reasons
unrelated to your migration. Insert the previous head into `alembic_version`
first, then upgrade.

**The default of a new state column is a product decision, not a detail.** For
a column feeding a reassuring status icon, `default=True` on an existing
installation asserts coverage nobody established; `default=False` admits
ignorance and makes someone decide deliberately. Record the choice and its
reasoning in the migration docstring.

## 17. Auth sweep: which routes carry no security dependency

Read the generated schema, not the handler source, for the first pass — the
absence of `security` on a path is a mechanical fact.

```python
import json
d = json.load(open("docs/openapi.json"))
rows = []
for p, v in d.get("paths", {}).items():
    for m, op in v.items():
        rows.append((op.get("security", "ABSENT"), m.upper(), p))
for sec, m, p in sorted(rows):
    print(sec, m, p)
```

Group by path prefix: within one resource, a mix of present and absent is the
finding — the guard was applied to some verbs and forgotten on a sibling.
Regenerate the schema before quoting it; a stale `openapi.json` is a pointer,
not evidence.

Per-file census (catches routes the schema file predates):

```bash
for f in app/api/v1/endpoints/*.py; do
  printf '%s routes=%s auth=%s\n' "$(basename $f)" \
    "$(grep -c '^@router\.' $f)" \
    "$(grep -c 'get_current_user\|require_capability\|require_admin' $f)"
done
```

`routes>0 auth=0` is the smoking gun; `routes>0 auth<routes` is an asymmetry
worth opening by hand.

Then the runtime proof — no token, no server:

```python
from fastapi.testclient import TestClient
from app.main import app
c = TestClient(app, raise_server_exceptions=False)
print(c.post("/api/v1/<suspect>/<verb>").status_code)   # 200/500 => reached the body
print(c.post("/api/v1/<known-guarded>/<verb>").status_code)  # 401 => control
```

`raise_server_exceptions=False` is required: a route that passes the auth gate
and then trips over uninitialised state returns 500, not 401 — and 500 still
proves the gate did not fire. Run the control in the same batch.

To show the side effect rather than a crash, inject a stub into the app state
the handler reaches for:

```python
class Stub:
    async def manual_trigger(self, cid): print("CALLED", cid)
app.state.detection_engine = Stub()
```

## 18. A migration column the ORM does not map

```python
from app.models.models import Detector
print([c.name for c in Detector.__table__.columns])   # DB schema
print(Detector.__mapper__.attrs.keys())               # what the ORM maps
```

A name present in the first list and absent from the second means the ORM
never persists it. Assigning it does not raise — SQLAlchemy keeps it as a
plain instance attribute:

```python
d = Detector(name="x"); d.is_online = True
print(d.is_online)                                   # True — and never flushed
print("mapped?", "is_online" in Detector.__mapper__.attrs.keys())  # False
```

Reading an attribute nobody set raises `AttributeError`, which is how the
missing column shows up at runtime instead of at write time.

## 19. Is the transport reachable from the event it promises?

An implementation with a real transport can still be unreachable from the
product's headline event. Grep the **callers** of the dispatcher, not its
definition:

```bash
grep -rn "send_to_all\|notify\.\|dispatch(" app/ --include="*.py" | grep -v __pycache__
```

If every call site is one background monitor handling one condition, the
transport works and the main path never reaches it. Then check the main path
explicitly for the dispatcher by name — zero hits there is the finding.

The same shape appears in a React surface: the API method exists, the hook
exists, and nothing calls the hook. `grep -rn "usePushNotifications\|getAlarmMedia" src/`
with only a definition and no call site is the equivalent of an unreachable
transport.
