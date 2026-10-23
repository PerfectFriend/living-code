# Async and file I/O in flutter_test widget tests

Depth for the fake-async rule in SKILL.md. Read when a widget test hangs, or
when a list/grid renders empty despite data existing on disk.

## Why the hang happens

`testWidgets` runs the body inside `FakeAsync`. FakeAsync owns the microtask
queue and advances time only when the test pumps. A real `dart:io` future
started *in that zone* enqueues its completion onto a queue nobody drains, so it
never resumes:

```dart
// NEVER completes under testWidgets
@override
void initState() { super.initState(); _load(); }

Future<void> _load() async {
  final s = await File(p).readAsString();  // pending forever in fake-async
  setState(() => _items = parse(s));
}
```

The widget stays in its loading branch. The test then asserts against the
loading branch and fails with "found 0 widgets", which reads exactly like a
rendering bug. It is not a rendering bug.

## Diagnostic that settles it in one run

Print all three layers in one throwaway test:

```dart
testWidgets('ДИАГНОСТИКА', (tester) async {
  await tester.runAsync(() => vault.store(artworkId: 'a', bytes: bytes));
  print('ДИАГ files=${vault.listSync()}');
  final idx = await tester.runAsync(() => vault.readIndex()) ?? [];
  print('ДИАГ store=${idx.map((e) => e.title).toList()}');
  await pumpApp(tester);
  print('ДИАГ texts=${tester.widgetList<Text>(find.byType(Text)).map((t) => t.data).toList()}');
  print('ДИАГ spinners=${find.byType(CircularProgressIndicator).evaluate().length}');
});
```

Non-empty files + non-empty store + only the app bar + a live spinner proves the
widget never applied its result. Delete this test once the cause is fixed.

## The working shape

Public State, so tests can reach the load handle:

```dart
class GalleryScreen extends StatefulWidget {
  @override
  GalleryScreenState createState() => GalleryScreenState();  // NOT _GalleryScreenState
}

class GalleryScreenState extends State<GalleryScreen> {
  late Future<void> ready;
  @override
  void initState() { super.initState(); ready = _load(); }
  Future<void> awaitReady() => ready;
  Future<void> refresh() async {
    setState(() => _loading = true);
    ready = _load();
    return ready;
  }
}
```

Test harness — every real operation inside `runAsync`:

```dart
Future<void> pumpGallery(WidgetTester tester) async {
  tester.view.physicalSize = const Size(1400, 1000);
  tester.view.devicePixelRatio = 1.0;
  addTearDown(tester.view.reset);

  await tester.pumpWidget(MaterialApp(
    theme: VgTheme.build(),
    home: GalleryScreen(vault: vault),
  ));
  await tester.pump();   // let initState mount the State

  await tester.runAsync(() async {
    final s = tester.state<GalleryScreenState>(find.byType(GalleryScreen));
    await s.refresh();   // re-run the read in a real event loop
  });
  await tester.pump();
}
```

Fixture helper, because fixtures are the same trap:

```dart
Future<void> seed(WidgetTester tester, {required String id, required List<int> bytes}) async {
  await tester.runAsync(() => vault.store(artworkId: id, bytes: bytes, title: t));
}
// cleanup too: await tester.runAsync(() => File(p).delete());
```

## Two API traps

- `await tester.runAsync(...)` returns `T?`, not `T`. Use `?? []` / `!`, or the
  analyzer rejects `.map` on a nullable.
- `tester.state<T>()` needs `T` to match the public State type exactly. If
  `createState` returns a private class, use `find.byType` on the widget and
  `state<State<Widget>>`-free access — or widen the State, which is also what
  makes the widget testable.

## What is not constructible

A tap handler runs inside the test's fake-async zone, so "tap Refresh, await,
assert new data" hangs by the same mechanism. Do not fight it:

- call the method the handler calls (`refresh()`) directly inside `runAsync`
- assert the button exists in a separate expectation
- say so in the test name, e.g. "повторное чтение подхватывает картину"

The handler itself is a one-line `onPressed: refresh`; it needs no test beyond
existing.

## Timing without hangs

Give protocol/socket reads a bounded timeout and treat expiry as "nothing more
arrived", never as an error:

```dart
PeerMessage frame;
try {
  frame = await link.nextOf(type, timeout: const Duration(milliseconds: 300));
} on TimeoutException {
  break;
}
```

`nextOf` default timeouts are seconds, not milliseconds — a 10 s wait in a
debug loop reads like a hang and buries the real assertion. `catchError` cannot
return `null` for a non-nullable `Future<T>`; use try/catch.

## Sanity check on the fake data

A deterministic generator used for both the "real" and the "substituted" value
makes the whole assertion vacuous — same seed means identical bytes means nothing
was actually substituted. Use distinct seeds, and add one known-answer vector
(SHA-256 of `"abc"`) so a broken hash implementation cannot make all tests pass.