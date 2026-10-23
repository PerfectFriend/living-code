# View model, headless tests, and the display defects

Concrete recipe for the `operator-ui-surfaces` rules. Paths are per project.

## The split

```
view_model.py     every decision, zero toolkit imports
main_pyside.py    widgets only — calls the view model, never computes
check_layout.py   probes geometry without a display
mutation_check.py the mutation harness
```

`view_model.py` must not import the GUI toolkit, not even transitively. Check
it mechanically so a later import does not quietly reintroduce the coupling:

```python
import ast, pathlib
tree = ast.parse(pathlib.Path("view_model.py").read_text())
banned = {"PySide6", "PyQt6", "PyQt5", "tkinter", "gi", "wx"}
hits = [n.module for n in ast.walk(tree)
        if isinstance(n, ast.ImportFrom) and (n.module or "").split(".")[0] in banned]
assert not hits, f"view model imports a toolkit: {hits}"
```

## Running the view-model suite headless

```bash
QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest tests/ -q
```

Any test that constructs a real window needs this. Without it the tests either
fail on a build agent or get skipped, and a skipped suite reports green. Set
it in the pytest config too (`pytest-env`, or an autouse fixture calling
`os.environ.setdefault`), so nobody has to remember the export.

## Rendering states as evidence

The surface has to be *looked at*, not described. One render per state that
matters, saved as PNG and shown to the user:

```python
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication
app = QApplication.instance() or QApplication([])
w = MainWindow(view_model.build(alarm_row))   # healthy / degraded / alarm
w.resize(720, 520); w.show()
app.processEvents()
w.grab().save(f"/tmp/state_{name}.png")
```

`offscreen` still lays widgets out and honours minimum-size hints, so it
catches clipping and overflow — which is why screenshots find defects a code
review did not.

## The layout probe

Catching an overflow before the screenshot:

```python
for wdg in window.findChildren(QWidget):
    hint = wdg.sizeHint()
    if hint.width() > window.width() - 2 * layout.contentsMargins().left():
        report(f"{wdg.objectName() or type(wdg).__name__}: "
               f"min {hint.width()}px > usable {usable}px")
```

The rule it encodes: a control row whose minimum width exceeds the window's
usable width puts a scrollbar on the status surface, and the scrollbar exists
precisely to let the state scroll out of view. Fix with a grid, not a scrollbar.

## The pluralisation table

Store all forms per unit, and select by a rule that covers the awkward numbers:

```python
UNITS = {
    "alarm":  {"one": "тревога", "few": "тревоги", "many": "тревог"},
    "camera": {"one": "камера", "few": "камеры", "many": "камер"},
}

def form(unit: str, n: int) -> str:
    u = UNITS[unit]                      # every selectable key exists
    if n % 10 == 1 and n % 100 != 11:  return u["one"]
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14: return u["few"]
    return u["many"]
```

Assert every form for the numbers that break naive rules, not just 0/1/2:

```python
@pytest.mark.parametrize("n,expected", [
    (0, "many"), (1, "one"), (2, "few"), (5, "many"),
    (11, "many"), (21, "one"), (101, "one"),
])
def test_plural_forms(n, expected): ...
```

A selector that keys on `"one"` vs `"other"` is where this dies: the `other`
branch reaches a key whose forms were never written, and the string is
interpolated from nothing.

## The counter that must not lie

```python
def camera_line(online: int | None, total: int | None) -> tuple[str, float | None]:
    if online is None or total is None:
        return "неизвестно", None          # no bar at all
    return f"{online} из {total}", min(1.0, max(0.0, online / max(total, 1)))
```

Two rules in six lines: unmeasured is not zero, and the ratio is clamped at the
point of painting so a fill can never contradict the number beside it.

## The mutation harness

Keep the mutants in a list of `(id, old, new)` and **assert each applied**:

```python
def apply(source: str, old: str, new: str) -> str:
    assert old in source, f"mutant did not apply: {old!r} not in source"
    return source.replace(old, new, 1)
```

Then run the suite per mutant and record the survivors by class. Expect a
meaningful number of survivors; a run where every mutant dies usually means the
harness is not mutating, not that the code is perfect.

Typical survivors worth knowing how to read:

| Survivor | What it usually means |
|---|---|
| Deleting an explicit zero/edge branch changed nothing | The general rule already covered it — dead code. Delete it, retarget the mutant at the general rule. |
| Removing a guard changed nothing | Doubled defence. Widen the other guard and see if many tests fail. |
| The file's bytes never changed | Substitution drifted. Assert and fix the harness. |
| A guard that recreates a timer survived | No test fires the path twice. Add the second-occurrence test, then re-run. |

That last row is the general form: **when a survivor points at resource
reuse, the missing test is a repeat.** Write it as an identity assertion
(`is` / same object), not as a check that the second run still looks right.
