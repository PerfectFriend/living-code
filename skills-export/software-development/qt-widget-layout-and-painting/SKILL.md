---
name: qt-widget-layout-and-painting
description: "Qt/PySide GUI layout and painting traps."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [qt, pyside6, pyside, pyqt, gui, layout, qpainter, offscreen-testing]
    related_skills: [desktop-app-rendering-debugging, systematic-debugging, capability-gap-audit]
---

# Qt widget layout and painting

## When to Use

- A Qt/PySide/PyQt window looks wrong and the layouts are all valid.
- A background, overlay or decoration is present but invisible, or draws in
  only part of the window.
- Two rows of controls sit on top of each other, or a bar is drawn across its
  own label.
- A button renders, looks correct, and does nothing when clicked.
- A settings/readiness panel ships permanently blank.

A green layout is not a correct layout. Most of what follows is Qt behaving
exactly as specified, with the specification not matching the intent. For
triggers about a rendered web or Electron app rather than a Qt widget tree,
use `desktop-app-rendering-debugging` instead.

## Test headless, and keep it that way

`QT_QPA_PLATFORM=offscreen` runs the real widget tree with no display, so the
whole suite can run on a machine without a screen. Set it in the test runner
rather than the shell, so the tests are portable.

Screenshot smoke renders (`.grab()` / `render()`) are the only way to catch a
painting defect — no layout assertion can, because the geometry is usually
valid and only the pixels are wrong. Render each distinct state, not just the
default, then look at them.

## A layout shares a cell; it does not overlap two children

Two widgets added to one `QVBoxLayout` with equal stretch **divide** the cell.
They do not stack. If the design needs one to cover the other — an artwork
behind a scrolling content pane, a full-bleed background — the covering widget
must come **out of the layout entirely**:

- construct it with the host as parent,
- `lower()` it to the back,
- assign its geometry yourself in the parent's `resizeEvent`,
- and do not let any layout manage it.

A layout re-applies geometry to its children on every activation, so a
layout-managed widget can never be made to cover its cell, however often you
reassign it afterwards. Symptom of getting this wrong: the background renders
at exactly a third of the window height with a band of flat colour beneath it,
and every test that only checks "is the widget visible" passes.

A `QScrollArea`'s viewport is opaque by default; set
`WA_TranslucentBackground` on both the area and the viewport or the background
never shows through.

## `setFixedHeight` does not change `sizeHint`

A layout sizes its rows from `sizeHint`. `setFixedHeight(34)` pins the widget
but leaves the hint reporting the inner label (say 17px), so a `QGridLayout`
happily squeezes two 34px rows into 17px each and they overlap — while
`height()` still reports 34 and every geometry probe looks right.

`setSizeHint` is protected, so overriding the `sizeHint` method is the way:

```python
def sizeHint(self):
    base = super().sizeHint()
    return QSize(max(base.width(), 120), self._ROW_H)   # text + gap + painted bar

def minimumSizeHint(self):
    return self.sizeHint()
```

`QGridLayout` has no `setMinimumHeight`; it has `rowMinimumHeight` per row,
which is what actually pins a row against a parent that wants the card to be
shorter than its contents.

## Cached `sizeHint` goes stale after `takeAt`

Clearing a grid with `takeAt` leaves the layout's cached hint stale — it
keeps reporting the height of the *previous* set of items, and a minimum
height computed from it comes out roughly a third of the real content. Prefer
measuring the widgets themselves over trusting a layout hint that was
invalidated by a structural change.

## Painted decoration must be inside the widget's own height

Anything drawn in `paintEvent` below the text is invisible to `sizeHint`
unless you say so, and is invisible to every layout unless the hint includes
it. Two consequences:

- A bar drawn at `self.height() - 7` sits against the bottom of the widget and
  strands the label above it — which reads as a layout bug because it is one.
  Put it at a fixed offset from the top and assert the text's geometry ends
  above it.
- Painted elements that can merge with a neighbour need an inset. Two bars at
  100% in adjacent columns, drawn edge to edge, meet across the gutter and
  read as one value. Inset the track from both ends, and assert the **inset
  constant** — not the gap between the two elements, which is gutter plus
  both insets and can never fall below the gutter, so such an assertion is
  green with the fix reverted.

## Wire controls by action name, never by their own text

Connecting a button's `clicked` to a handler that dispatches on `text()` looks
like a clean design and breaks the moment the language changes: the label is
translated on every state refresh and the button silently stops calling
anything. Store the action name on the widget and dispatch on that.

A button with **no** `clicked.connect` at all is a whole class of defect that
renders perfectly — four dead buttons look exactly like four working ones.
Assert that each control carries its action name and that clicking each one
invokes something, and check this on any window you rewrote or refactored,
since a rewrite is where the wiring is lost.

## A panel with no writer is empty forever

A configured read-only panel (`QTextEdit`, a status list) with no call site is
the same defect as a dead button: painted, measured, captioned, unreachable.
Before assuming a panel is populated, grep for the setter across the whole
project — if nothing calls it, the panel will be blank in every state.

An empty box under a heading reads as a *failed check*, which on a status
screen is the one thing that must never be a guess. Seed it with an honest
"not run yet" line, and make the relevant control actually run the check. Two
things to watch: the check is usually synchronous and filesystem-touching, so
run it on the button rather than at construction; and pass the path the check
expects, not the directory the module happens to live in — pointing a
project-root check at the app's own folder makes every path check report a
file that is sitting two directories up.

Also guard it: wrap the check so an exception writes the failure into the
panel instead of taking the window down, and assert that behaviour.

## Paint layers, don't stack order hacks

Draw the artwork first, then a veil whose alpha is heaviest where the
painting is brightest, then the panels. A light veil is a false economy: a
bright swirl sits directly under a number and the number stops being
readable, which on a status screen is the whole failure the design exists to
prevent. Panels that carry text should be near-opaque; glass is for the space
between them, not behind the digits.

## Assets the build needs must survive `.gitignore`

A broad media ignore (`*.png`) keeps camera stills out of the repository and
quietly keeps out the artwork the window paints from. The window still starts
without it — which is exactly why nothing notices — and it starts looking
broken. Add a negation and a test that the files exist on disk:

```gitignore
*.png
!ui/assets/backdrop_*.png
```

The test that the window *starts* without the asset and the test that the
asset *is* committed are both worth having, and they assert different things.

## Reference

- `references/qt-widget-traps.md` — the API-level traps in table form:
  protected `setSizeHint`, `QMargins` without `spacing()`, `QGridLayout`
  minimum height by row, stale cached hints, translucent viewports.
