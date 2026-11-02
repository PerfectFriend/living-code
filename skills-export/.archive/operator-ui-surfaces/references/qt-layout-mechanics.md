# Qt layout mechanics that defeat painted widgets

Every rule here came from a defect that rendered fine and asserted fine. They
share one mechanism: **Qt sizes a widget from its hints, and a widget that
paints pixels has no opinion about how tall those pixels make it.**

## Covering a host with a backdrop

Two widgets with equal stretch in one `QVBoxLayout` **divide** the cell — they
do not overlay. The symptom is a backdrop that fills a third of the height
with a letterboxed band beneath it, and the layout is valid, so nothing fails.

The only way to make one widget cover another is to stop managing the coverer:

```python
self._backdrop = Backdrop(outer)          # child of the host
self._backdrop.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
self._backdrop.setGeometry(outer.rect())
self._backdrop.lower()                    # NOT added to any layout
```

A layout re-applies geometry on every activation, so a managed widget can
never fill its cell however often you reassign it. Drive the geometry from the
window's `resizeEvent`, and also once in `showEvent` — at construction the
host is still 0x0 and no resize ever arrives for a widget that stays at its
default.

Assert it by resizing through several sizes and comparing the artwork's size
to its host's.

## sizeHint, setFixedHeight, and painted regions

```python
self.setFixedHeight(34)          # pins the widget
```

...and `sizeHint` still reports the 17px its inner labels need. A
`QGridLayout` sizes rows from `sizeHint`, so two 34px meters collapse into
17px rows and the second lands on top of the first.

- `setSizeHint()` is **protected** — override the method instead:

```python
def sizeHint(self):
    base = super().sizeHint()
    return QSize(max(base.width(), 120), self._ROW_H)   # text + gap + filament

def minimumSizeHint(self):
    return self.sizeHint()                              # or the old answer wins
```

- Anything drawn outside the child widgets must be **added to the hint**: a
  filament under a label, a corner accent, a notched border. Painted pixels
  cost the widget no height unless the hint says so.

## A floor computed from a stale hint is a wrong floor

```python
grid.setRowMinimumHeight(r, bar_h)      # a grid has NO setMinimumHeight
container.setMinimumHeight(container.layout().sizeHint().height())
```

Two traps, both hit:

- `layout.sizeHint()` goes **stale** after `takeAt` / clear-and-refill. It
  kept reporting the previous children's height, so the floor came out 48px
  against 144px of real content and the card was compressed anyway. Measure
  from the widgets: `rows * bar_h + (rows-1) * spacing` plus margins.
- A grid is **empty when its card is built**, so a floor set in `__init__` is
  zero. Compute it where the children are added.

Also: `QMargins` has no `spacing()` — that belongs to the layout. And
`QLayout.takeAt()` returns an item whose `.widget()` may be `None` once
`setParent(None)` has been used to retire children; guard it.

## Painted bar across its own label

A bar drawn at `self.height() - 7` pins itself to the bottom of the widget and
leaves the label stranded above it. Drawn at a hardcoded `y=22` inside a 34px
widget whose label fills all 34px, it cuts straight through descenders.

Put the filament at a **fixed offset from the top** and give the text row its
own height:

```python
self.TEXT_H = 17
self.BAR_TOP = 26
self.BAR_H = 5
```

Then assert `label.geometry().y() + label.geometry().height() <= BAR_TOP`.
Geometry, not eyeballs.

## Detecting overlap in a grid

Comparing **consecutive** widgets mixes a neighbour with a same-column wrap
and reports false overlaps. Test every pair, and overlap means *both* axes
cross:

```python
x_overlap = a.x() < b.x() + b.width() and b.x() < a.x() + a.width()
y_overlap = a.y() < b.y() + b.height() and b.y() < a.y() + a.height()
assert not (x_overlap and y_overlap)
```

## The geometry probe

When a layout defect is suspected, measure before editing. This answers in one
shot what a screenshot only hints at:

```python
w = MainWindow(); w.resize(880, 660); w.show(); app.processEvents()
for b in w._meters:
    g = b.geometry()
    print(g.x(), g.y(), g.width(), g.height(), "| hint h:", b.sizeHint().height(),
          "| minH:", b.minimumHeight(), "| maxH:", b.maximumHeight())
print("rows:", [w.eq_grid.rowMinimumHeight(r) for r in range(2)])
print("card: minH", w.eq_card.minimumHeight(), "geom h", w.eq_card.height(),
      "need", w.eq_card.layout().sizeHint().height())
```

`sizeHint` far below `height()` is the signature of a squeezed row. Card
`minimumHeight` below its own `sizeHint().height()` is the signature of a
stale-hint floor. Neither is visible in a passing test suite.
