# Qt widget traps

API-level traps that cost time on PySide6/PyQt. Each one behaves exactly as
documented; the trap is the assumption that the documented behaviour is the
one you want.

## Methods that do not exist, or are not yours to call

| You want | You actually get | Use instead |
|---|---|---|
| `widget.setSizeHint(...)` | `AttributeError` — protected | override the `sizeHint()` method |
| `layout.setMinimumHeight(...)` | `AttributeError` | `QGridLayout.rowMinimumHeight(row, px)` per row |
| `margins.spacing()` | `AttributeError` — `QMargins` has no spacing | `layout.spacing()` |
| `grid.itemAt(i).widget()` after `takeAt` | returns an item with a `None` widget | guard on `is not None`; do not `setParent(None)` before reading |

A protected method that "should" exist is a strong signal you want an
override, not a call. Check the API before assuming a workaround.

## Layout

**Equal stretch divides, it does not stack.** Two widgets with stretch 1 in
one `QVBoxLayout` each get half (or a proportional share) of the cell. To
cover rather than share, the covering widget must be outside the layout:
parent it to the host, `lower()` it, and set its geometry in `resizeEvent`.
A layout re-applies geometry on every activation, so nothing you do to a
managed widget after construction survives.

**`setFixedHeight` pins the widget, not the hint.** Layouts size rows from
`sizeHint()`, which still reports the inner label. Override `sizeHint()` and
`minimumSizeHint()` to include anything you paint below the text.

**A parent shorter than its contents squashes rows, it does not scroll.**
Set an explicit floor from the children's real heights. A `setMinimumHeight`
computed from a layout's `sizeHint` right after `takeAt` reads the *previous*
contents, so measure the widgets instead.

**An opaque `QScrollArea` viewport hides anything behind it.** Set
`WA_TranslucentBackground` on the area *and* on `viewport()`.

**An event filter only sees events that happen.** A widget that is still at
its default size when you install the filter may never resize, so the coverer
never gets sized. Assign the geometry once explicitly in `showEvent` as well
as on resize.

## Painting

**Inset a track when a neighbour can merge with it.** Two bars at 100% in
adjacent columns meet across the gutter and read as one number. Inset both
ends. When you test this, assert the inset constant — the gap between the
two elements is gutter plus both insets and can never drop below the gutter,
so a gap assertion passes with the fix reverted.

**A bar positioned from the bottom of the widget detaches from its label.**
`self.height() - N` pins it to the widget edge and strands the text above.
Position from the top, and assert the label's geometry ends above the bar.

**A panel carrying text must be near-opaque.** Translucency over artwork makes
numbers unreadable at exactly the moment the picture is brightest. If a layer
sits between artwork and text, its alpha should be *highest* where the
artwork is lightest.

**Missing artwork must degrade, not raise.** Load assets through a helper that
returns `None` on absence and have the painter fall back to a flat fill. Then
a clone without the asset starts a working — if plain — window instead of
crashing on startup.

## Controls

**Dispatch on a stored action name, not `text()`.** Labels are re-translated
on every state refresh; a button wired through its own text silently stops
calling anything.

**No `clicked.connect` renders perfectly.** A rewritten window loses its wiring
and every button still looks correct. Assert that each control carries its
action name and that clicking invokes something.

## Panels

**A panel with no call site is blank forever.** Grep for the setter across the
whole project. An empty box under a heading reads as a failed check, so seed
it with an honest "not run yet" string and wire the control that fills it.

**Pass the path the check expects, not the module's own directory.** A
project-root check pointed at the app's own folder reports every file as
missing — including one sitting two directories up.

**Wrap a blocking check.** It is synchronous and filesystem-touching, so run it
on a button rather than at construction, and catch exceptions so a failed
check writes its failure into the panel instead of taking the window down.
