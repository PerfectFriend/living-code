---
name: operator-ui-surfaces
description: "Use when building an operator GUI: tray, window, panel."
version: 1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [ui, desktop, pyside6, qt, operator, mutation-testing, observability]
    related_skills: [capability-gap-audit, security-platform-dashboard, systematic-debugging, llm-code-audit]
---

# Operator UI surfaces

## When to Use

- Building or replacing a desktop window, tray menu, status panel or admin
  console that reports the state of a running system.
- A surface exists and renders, but nobody can say whether what it shows is
  true — or whether the numbers on it are measured at all.
- Any GUI whose displayed numbers drive a decision: drive to the site, or
  don't.

The governing rule, inherited from `capability-gap-audit`: **a screen that
asserts what it never measured is the same defect as an endpoint that returns
a constant.** It is worse, because the operator trusts it. Everything below is
how to keep a GUI from lying while still looking finished.

## Beauty is a gate, not a nicety

This user's standing instruction on this work is `ДЕЛАЙ КРАСИВО!` — treat
"make it beautiful" as a requirement with a verification step, the same way
you would treat a test suite. Concretely:

- Ship a real screenshot as evidence, not a description of the layout. Render
  the surface in each state that matters (healthy, degraded, alarm) and look
  at the pixels. Text-only review of a GUI is how a clipped label ships.
- Polish means the state is legible at a glance: one prominent verdict, the
  number behind it, and the named reason underneath. Not a report with four
  equally-weighted buttons where the reader must work out which line matters.
- "Nothing extra" is also a requirement. A window showing a self-check dump
  where the operator came to see the state is clutter.

### Artwork: generate it, do not compute it

This user is explicit that procedurally drawn decoration is not acceptable —
`не векторное убожество рисуемое алгоритмами`. A painter that only emits
gradients, swirls and rounded rects produces the thing it can calculate, not
the thing that looks good. The house style is **CyberPunk + Van Gogh +
Gaudi**: impasto strokes with a luminous core, neon discharge over the
warm centre, broken mosaic planes, and generous near-black negative space for
the text to sit on.

Generate backdrops with a real image model, one per state, and commit the
PNGs. Routing, the per-request quirks, and the credit-vs-reservation
diagnostic are in `references/generative-backdrops.md`.

**Text still wins.** Veil the painting hard enough that a bright swirl cannot
sit under a number, and darken the luminous core hardest — that is the part
bright enough to swallow text. On a security screen an unreadable count is
the one failure the whole design exists to prevent; the painting is
decoration, the digits are the product.

## Split the decisions from the toolkit, or the UI cannot be tested

Put every decision in a module that imports **no GUI toolkit**: state names,
colours, wording, pluralisation, counter arithmetic, problem ordering,
severity ranking. The window module holds widgets and nothing else.

Why it is not fastidious layering: it is what makes the surface testable on a
machine with no display. The decision module then runs under
`QT_QPA_PLATFORM=offscreen` and its whole suite executes on a headless CI
runner instead of being skipped. A GUI whose logic is only reachable through
widgets has no tests on a build agent, which in practice means no tests.
Enforce the split with an AST check so a later import cannot quietly
reintroduce the coupling.

Recipe and the offscreen invocation: `references/view-model-and-headless-tests.md`.

## Import the shared vocabulary, never restate it

The tray, the dashboard and the window all describe the same system state. If
each re-declares the state names, colours and wordings, they drift — and the
drift is invisible until two surfaces disagree in front of a user. Import the
vocabulary from the service/domain module that already owns it.

Corollary: a status word, a colour and a phrase are one decision in one place.
A surface that hardcodes `"degraded"` next to a colour it picked itself is two
decisions wearing one label.

## `None` is not `0`, and a ratio cannot exceed its own track

Three display defects that all mean *the screen asserted something it did not
measure*. Each shipped behind a fully green suite.

- **Unmeasured shown as zero.** A counter whose data is `None` renders as
  "0 of 8". For the person deciding whether to drive to a site, `None` and
  `0` are opposite claims. Render unmeasured as "unknown" and draw **no** bar
  at all — an empty bar and a full bar both assert a measurement.
- **A fill that overruns its track.** A ratio computed as `count / total` with
  `count > total` (late data, duplicates, a total that shrank) paints past
  the end of its own track, so the bar contradicts the number printed beside
  it. Clamp the ratio to `[0, 1]` at the point of painting.
- **A plural key the selector can return but nobody filled in.** Choosing
  `"unit.alarm"` for 1 and `"unit.alarms"` for everything else, while only
  the first has its forms defined, sends every other count down an unfilled
  path. When a selector picks between keys, define all forms for **every** key
  it can return, and test the numbers that break naive rules — teens
  (`11`, `21`, `101`) and zero.

## Do the layout arithmetic before you claim it fits

Sum the minimum widths of a row and compare against the usable window width
*including padding*. A row of buttons needing more than the window puts a
horizontal scrollbar on the status screen — and the scrollbar's whole purpose
is to let the reader scroll the state itself off the edge. Prefer a grid over
one wide row, set an honest minimum width, and disable scrollbars on a surface
whose content is designed to fit. Then verify by rendering.

## Equal stretch shares a cell; it does not overlay

Two widgets with the same stretch in one `QVBoxLayout` **divide** the cell.
They do not cover each other. This is the mechanism behind every "my
background only fills a third of the window" symptom, and no test fails
because the layout is perfectly valid.

To make a backdrop *cover* its host, take it out of the layout entirely: a
child of the central widget, not added to any layout, `lower()`ed, and given
`setGeometry(host.rect())` from the window's own `resizeEvent`. A layout
re-applies geometry on every activation, so a managed widget can never fill a
cell however often you reassign it.

Assert it: resize the window through several sizes and check the artwork's
size equals its host's. A painting pinned at its first size shows up
otherwise only as a letterboxed band along one edge.

## `sizeHint` is what layouts read, and it is a lie about painted pixels

`setFixedHeight(34)` pins the widget but leaves `sizeHint` reporting whatever
its child labels need. A `QGridLayout` sizes its rows from `sizeHint`, so two
34px rows collapse into 17px each and the second lands on top of the first —
a defect invisible to every assertion except a geometry one.

- `setSizeHint()` is **protected**; override `sizeHint()` (and
  `minimumSizeHint()`, which otherwise keeps answering with the child label's
  height) instead.
- A widget that **paints** anything — a filament under a label, a notched
  border, a corner accent — must add that painted region to its hint. Painted
  pixels cost the widget no height unless the hint says so.
- A grid layout has no `setMinimumHeight`. `setRowMinimumHeight(row, h)` is
  the API that actually pins a row.
- `layout.sizeHint()` goes **stale** after `takeAt`/clear-and-refill: it kept
  reporting the height of the *previous* children, so a container floor
  computed from it came out 48px against 144px of real content. Measure a
  floor from the widgets themselves, and compute it where the children are
  added — a grid is empty when its card is built.
- `QMargins` has no `spacing()`; that is a property of the layout.

The general rule: **a layout and a painted widget disagree about what "tall"
means.** Whenever you draw instead of using a layout, the hint is the only
thing keeping the two in agreement — assert geometry, don't trust the eye.

Recipe and a geometry probe: `references/qt-layout-mechanics.md`.

## A wholesale rewrite deletes behaviour, not just formatting

Rewriting a window module to a new visual style loses every `connect()` that
was not retyped. Four buttons rendered perfectly and were silently dead —
they look identical to working ones, and a test only finds it if one clicks
them.

- After any rewrite, grep the file for `connect(` and confirm each control is
  present. Compare the count against the old version.
- **Wire by action name, never by the control's own text.** A button connected
  to its label works until the language changes, at which point it silently
  calls nothing. Store the action on the widget and connect to that.
- When tests break after a rewrite, ask first whether the rewrite **deleted
  behaviour**. A test that fails on a stylesheet assertion is usually a stale
  anchor; a test that fails on a callback is usually a real regression. Fix
  the anchor, keep the regression fix.
- Re-anchor stale tests on what is now actually rendered (`paintEvent` state,
  not `styleSheet()`), or they will pass on a window that renders every state
  identically.

## Statefulness has a test for the second occurrence

Any resource a GUI creates and must not duplicate — a blink timer, a
subscription, a thread, a socket, a QTimer — is a defect that only appears on
*repeat*, and a test that triggers the path once cannot see it. Recreating a
timer per event instead of reusing it looks fine in a demo and leaks a timer
per alarm in production.

Rule: every stateful UI behaviour gets a test that fires it **twice** and
asserts reuse (same object identity) rather than merely a correct-looking
result. A first-occurrence-only test is what lets a `if True` guard survive.

## Prove the presentation layer with mutation, and read survivors correctly

A green suite over a view model proves the arithmetic, not the wiring. Mutate
it: flip each condition, delete each explicit branch, widen each clamp. Then
classify every survivor before you report a number:

- **The defence is doubled** — removing a layer changed nothing because the
  property is enforced twice. Widen the *other* layer; if blowing that open
  fails many tests, the property is genuinely pinned.
- **The mutation was equivalent** — it survived because the general case
  already produced the same output, so the line you deleted was dead code.
  Delete it from the source, then retarget the mutant at the general rule. A
  surviving mutation is sometimes a finding about the code, not the test.
- **The mutation never applied** — string substitution no-ops silently when
  the surrounding source has drifted one token. Assert the mutation changed the
  file before believing the result; these two look identical in the output.

Report the count you actually justified, and say which survivors were
equivalent.

## Surface the named thing, never a generic label

"Equipment problem" and "camera 3 at Gate unreachable for 4 min" are different
products. A GUI is the last place this can still go wrong, because a vague
label looks finished. Carry enough per-issue detail (name, site, kind,
last-seen) through to the rendered line, and never let a status colour be the
only carrier of meaning — a user who cannot distinguish the hues gets a
reassuring green over a broken site.

## Threat model belongs to the owner, not to the hardening checklist

A test bench that answers to nothing does not get credential re-issue, key
rotation or a rotation nag. Item is real; priority is the owner's call — raise
it once in a sentence, record the answer, and spend the effort on the parts of
the system that are live. See `capability-gap-audit` for the standing rule on
sizing a plan against the product that actually exists.

## On handing this work back

Say plainly what is not wired. A window module that is self-contained but is
not yet the launch path is a real decision pending, and saying "not done" is
worth more than implying the surface is live. State the options rather than
picking one silently.

## References

- `references/view-model-and-headless-tests.md` — the file split, the
  offscreen invocation, the mutation harness, the layout probe, the
  pluralisation table, and a worked example of the display defects.
- `references/generative-backdrops.md` — generating the artwork instead of
  computing it: the house style as a prompt, the OpenRouter image route, the
  `max_tokens` reservation trap, and keeping text readable on top.
- `references/qt-layout-mechanics.md` — covering a host with a backdrop,
  `sizeHint` vs painted pixels, stale `sizeHint` after `takeAt`, the geometry
  probe, and detecting grid overlap correctly.
