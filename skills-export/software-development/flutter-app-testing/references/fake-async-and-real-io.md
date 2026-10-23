# fake-async and real I/O in widget tests

Deep reference for `flutter-app-testing`. Every pattern here was needed because
the default (`pump` + real file I/O) hangs silently rather than erroring.

## Why the default hangs

`flutter_test` binds the test body to a fake async zone. `await tester.pump(n)`
advances the fake clock by `n`, draining the microtask queue. A `Future` from
`File.readAsBytes` completes on the **real** event loop, which the fake clock
does not drive.

Three facts follow, and together they explain every confusing symptom:

1. A file future started under the fake zone **never completes**. There is no
   error, no timeout, no warning — it simply stays pending.
2. `await tester.runAsync(...)` releases the *test's own* async work to the real
   loop. It cannot rescue a future that the widget already started in the fake
   zone.
3. Therefore the widget's load must be **restarted** inside `runAsync`, or the
   widget's own load must be the thing the test awaits — which is only possible
   if the test can invoke it.

## Pattern A — widget starts the load (the real app path)

Make the state class public, keep the future, and give the test a way to re-run
the load on the real loop.

```dart
class GalleryScreenState extends State<GalleryScreen> {
  List<GalleryItem> _items = [];
  String? _error;
  bool _loading = true;

  late Future<void> ready;          // in-flight load, observable

  @override
  void initState() {
    super.initState();
    ready = _load();
  }

  Future<void> refresh() async {
    setState(() => _loading = true);
    ready = _load();
    return ready;
  }

  Future<void> _load() async {
    try {
      final index = await widget.vault.readIndex();   // real I/O
      final items = <GalleryItem>[];
      for (final e in index) {
        if (!widget.vault.has(e.artworkId)) continue;
        items.add(GalleryItem(
          entry: e,
          bytes: Uint8List.fromList(await widget.vault.read(e.artworkId)),
        ));
      }
      items.sort((a, b) => b.entry.receivedAt.compareTo(a.entry.receivedAt));
      if (!mounted) return;                 // guards setState after dispose
      setState(() { _items = items; _loading = false; _error = null; });
    } catch (e) {
      if (!mounted) return;
      setState(() { _loading = false; _error = 'не читается галерея: $e'; });
    }
  }
  ...
}
```

In the test:

```dart
Future<void> pumpGallery(WidgetTester tester) async {
  tester.view.physicalSize = const Size(1400, 1000);
  tester.view.devicePixelRatio = 1.0;
  addTearDown(tester.view.reset);

  await tester.pumpWidget(MaterialApp(
    theme: VgTheme.build(),
    home: GalleryScreen(vault: vault, onBack: () {}),
  ));
  await tester.pump();                    // let initState mount the State

  await tester.runAsync(() async {
    await tester.state<GalleryScreenState>(find.byType(GalleryScreen)).refresh();
  });
  await tester.pump();                    // render the setState result
}
```

Note the ordering: `pump()` **first**, so `State` exists and `tester.state` can
find it; then `runAsync`; then `pump()` to paint.

## Pattern B — the test writes the fixture itself

Any file write in the test body has the same constraint. Put it in a helper so
no call site can forget:

```dart
Future<void> seed(
  WidgetTester tester, {
  required String id,
  required List<int> bytes,
  String title = 'Картина',
}) async {
  await tester.runAsync(() => vault.store(
        artworkId: id, bytes: bytes, title: title, authorName: 'Алиса',
      ));
}
```

```dart
await seed(tester, id: 'art_1', bytes: tinyPng(), title: 'Звёздная ночь');
await pumpGallery(tester);
```

The failure this prevents is subtle: if the file that *writes* the fixture is
outside `runAsync`, the test hangs at the write and the widget is never even
pumped — so the symptom points at the fixture, not at the screen. When the
first test in a file happens not to write anything, it passes, and the file
looks healthy until you count the failures.

Deletions in cleanup need it too:

```dart
await tester.runAsync(() => File('${dir.path}/art_ghost.bin').delete());
```

## Pattern C — the tap cannot be tested

A button whose callback starts the load will always run inside the fake zone:

```dart
IconButton(icon: const Icon(Icons.refresh), onPressed: refresh),
```

Tapping it and then awaiting `awaitReady()` deadlocks — the future it awaits was
created in the fake zone and cannot advance. Do not "fix" this by adding delay
loops. Test the behaviour the button delegates to, and assert the control
separately:

```dart
final state = tester.state<GalleryScreenState>(find.byType(GalleryScreen));
await tester.runAsync(state.refresh);
await tester.pump();

expect(find.text('Появилась'), findsOneWidget,
    reason: 'повторное чтение обязано подхватить новую картину');
expect(find.byIcon(Icons.refresh), findsOneWidget,
    reason: 'кнопка обновления обязана быть на экране');
```

Say in the comment *why* the tap is bypassed, so the next reader does not
"solve" it by making the assertion weaker.

## Pattern D — `runAsync` returns nullable

```dart
Future<T?> runAsync<T>(Future<T> Function() callback);
```

Every call site needs a null-handling decision. Prefer a typed fallback over `!`:

```dart
final idx = await tester.runAsync(() => vault.readIndex()) ?? [];
final bytes = await tester.runAsync(() => f.readAsBytes()) ?? Uint8List(0);
```

## Why a three-line diagnostic print beats twenty minutes of guessing

When the screen shows a spinner and the assertions fail, the useful question is
not "what's wrong with the widget" but "what do the three layers each hold".
Print all three:

```dart
print('ДИАГ files=${vault.list()}');
print('ДИАГ index=${idx.map((e) => e.title).toList()}');
print('ДИАГ texts=${tester.widgetList<Text>(find.byType(Text))
    .map((t) => t.data).whereType<String>().toList()}');
print('ДИАГ spinner=${find.byType(CircularProgressIndicator).evaluate().length}');
```

This distinguishes the three candidate causes in one run:

| files | index | screen | meaning |
|---|---|---|---|
| ✓ | ✓ | spinner | load not finishing → fake-async |
| ✓ | ✓ | data, wrong text | filtering/sorting, not loading |
| ✗ | ✓ | data | reader never touched disk |
| ✗ | ✗ | empty | fixture was never written |

Delete the diagnostic before committing — a `print` in a test that passes
silently is noise the next reader has to decode.

## Cleanup discipline

`addTearDown(tester.view.reset)` for a resized view, and a bounded teardown for
sockets:

```dart
Future<void> tearDownLinks() async {
  for (final l in [clientLink, serverLink]) {
    try {
      await l.dispose().timeout(const Duration(seconds: 2));
    } catch (_) {
      // обрыв не удалось довести до конца — не страшно, сокет отомрёт
    }
  }
  try {
    await server.stop().timeout(const Duration(seconds: 2));
  } catch (_) {}
}
```

Temporary directories also need the same care — `delete(recursive: true)` after
the test, guarded by `exists()`.