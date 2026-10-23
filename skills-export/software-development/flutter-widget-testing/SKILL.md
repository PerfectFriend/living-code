---
name: flutter-widget-testing
category: software-development
description: "Use when flutter_test widget tests hang or assert nothing."
tags: [flutter, dart, widget-test, fake-async, runasync, testing, file-io]
---

# Flutter Widget Testing

Class-level skill for `flutter_test` widget tests. Covers the failure modes that
make a widget test pass vacuously, hang forever, or quietly assert nothing.

## When to use
- Writing or debugging `testWidgets` that load data, touch disk, or show progress
- Symptom: widget test hangs; or a list renders empty; or every assertion passes
  against a widget that never finished loading

## The rule that costs the most when missed

**A file/socket/timer future created inside fake-async never completes.**
`testWidgets` runs in a `FakeAsync` zone that owns the microtask queue. Any real
I/O future started by widget code (`initState` → `File.readAsString`) is created
in that zone and stays pending forever. The widget shows its spinner forever and
the test asserts against a half-built UI — which is how a gallery test "passed"
showing zero artworks while two were on disk.

`tester.runAsync()` around your own sleep does **not** help: it releases the
*calling* test's zone, not a future another zone already created.

**Fix: make the load re-triggerable and start it inside `runAsync`.** Expose the
State (public `createState` return type) and keep a `ready`/`refresh()` handle:

```dart
class GalleryScreenState extends State<GalleryScreen> {
  late Future<void> ready;

  @override
  void initState() { super.initState(); ready = _load(); }

  Future<void> refresh() async {
    setState(() => _loading = true);
    ready = _load();
    return ready;
  }
}
```

Then in the test — every real I/O (fixtures included) goes inside `runAsync`:

```dart
await tester.runAsync(() => vault.store(artworkId: 'a', bytes: bytes));
await tester.pumpWidget(app);
await tester.runAsync(() async {
  final s = tester.state<GalleryScreenState>(find.byType(GalleryScreen));
  await s.refresh();          // re-run the read in a real event loop
});
await tester.pump();
```

`await tester.runAsync(...)` returns nullable — `?? []` / `!` it or the analyzer
will block you. See `references/async-and-io.md` for the full recipe, including
what to do about button handlers (a tap handler also runs in fake-async, so a
"tap the refresh button and assert" test is not constructible — call `refresh()`
directly and assert the button exists separately, and say so in the test name).

## Vacuous-green tests beyond fake-async

Fake-async is the loud failure. These three are quiet — the suite is green and
proves nothing.

### Fixture smaller than the protocol's unit of work

Count `fixture size / protocol threshold` BEFORE writing the test. Under 3, the
test cannot express the behaviour it claims to.

A 24 KB file with a 48 KB chunk size is **one** chunk, so "received half, the
link dropped, resumed" has no half to speak of — it passed while asserting
nothing. Size the fixture so chunking, partial receipt and resume all have room.

When a user notes the fixture is far below the real working range ("картина
всего 24 КБ, они же по мегабайту"), they are right: test the real range, not
the size that is convenient. Print transfer stats (chunks, bytes, ms) into the
run output — it's the only way the real throughput ever becomes visible.

### One deterministic seed for both the honest and the forged data

A pseudo-random generator with a single hardcoded seed makes the "forged"
bytes **byte-identical** to the declared ones, so a test asserting "corrupt
input is rejected" goes green having never rejected anything.

Seed must be a required parameter, and the honest and hostile fixtures must
use **different** seeds. Same class as a mock returning the very object it is
meant to stand in for.

### A stream helper that reads only one message type

If a receiver must reject a payload that arrives without its announcement
(anti-spam), then a helper reading only the payload type fails on *correct*
protocol behaviour and sends you chasing "the data isn't arriving". A stream
drain must accept **every** message type. This specific miss repeated three
times in one session — write the general `drain()` once instead of a fresh
one-message parse per test.

## Other rules

- **Fixture writes are I/O too.** `vault.store(...)` in `setUp`/`testWidgets` hangs
  the same way the widget's load does. Wrap every fixture write, and every
  `File.delete`, in `runAsync`. A test that writes no fixtures and passes is a
  tell that you are not testing the data path at all.
- **Assert data reached the widget, not just the store.** Prove the pipeline by
  printing the three layers separately (files on disk / store contents / texts
  rendered). That one diagnostic test replaced ~20 minutes of guessing.
- **A test that passes on the empty case proves nothing.** If the failure you
  are hunting only appears with data present, a test whose fixture generation
  itself is broken will go green. Make the fixture deterministic and assert the
  fixture before asserting the widget.
- **Decoding is not free.** Wrap `Image.memory` (and similar) in an
  `errorBuilder` in the widget under test — one corrupt artifact must not take
  down a whole list — and cover it with a test that feeds non-image bytes.
- **Never trust a file on disk during a resume/recovery path.** Persist the
  expected hashes alongside the partial data and re-verify every restored
  piece on load; a tampered `.part` is otherwise a way to get someone else's
  content displayed as yours. Cover it with a hostile fixture (different seed)
  asserting zero pieces accepted.

## Pre-commit checklist for a new test

1. `fixture size / protocol threshold >= 3`?
2. Different seeds for honest vs hostile fixtures?
3. Does the drain helper accept all message types?
4. Is every I/O call inside `runAsync`?
5. Did it fail before the feature existed? (A new-fixture test green on the
   first run is a reason to hunt for the assertion it isn't making.)

## Verify
```bash
flutter analyze                                    # 0 issues is the bar
flutter test                                       # full suite
flutter test test/<file>.dart --plain-name '<test>'  # one case, fast
flutter test --reporter expanded | grep -E '\[E\]|All tests'
```
Run the full suite 3x before committing — widget tests are the flakiest thing in
a Flutter repo. Per-test-name loops that re-invoke `flutter test` are slower than
one expanded run; prefer one run and grep.