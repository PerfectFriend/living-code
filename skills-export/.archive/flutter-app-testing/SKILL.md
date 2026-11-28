---
name: flutter-app-testing
description: "Test Flutter apps that read files or open sockets."
version: 1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [flutter, dart, testing, widget-test, sockets, fake-async]
    related_skills: [test-driven-development, systematic-debugging, capability-gap-audit]
---

# Testing Flutter apps that touch the real world

## When to Use

Any Flutter/Dart test where the code under test opens a **file**, a **socket**,
or otherwise awaits real I/O — gallery screens reading a directory, a chat
client on a `PeerLink`, a downloader resuming from disk. The widget-test rules
below assume the widget does real work; `flutter_test` does not make that
easy, and the default behaviour fails silently.

## The rule that costs the most time

**A file future created inside the widget's fake-async zone never completes.**

`flutter_test` runs the widget tree under a fake clock. A future created there
holds its completion in a microtask queue that only advances when the test
advances it — and real I/O does not run on that clock. The symptom is not an
error. The widget sits on its loading state forever, and the test reads that
as "there is no data":

```dart
// Reads from disk in initState → never finishes under test.
await tester.pumpWidget(app);
await tester.pump();
expect(find.text('Звёздная ночь'), findsOneWidget);   // fails: nothing loaded
```

Waiting from the outside does not help either — `runAsync` releases the *test's*
work, not a future the widget already started in the fake zone.

**Fix: make the load startable and awaitable from the test, then start it inside
`runAsync`.** Make the `State` class public rather than `_FooState`, expose the
in-flight future, and give it a name the test can call:

```dart
class GalleryScreenState extends State<GalleryScreen> {
  late Future<void> ready;

  @override
  void initState() {
    super.initState();
    ready = _load();            // real app: fine
  }

  Future<void> refresh() async {
    setState(() => _loading = true);
    ready = _load();
    return ready;
  }
}
```

```dart
await tester.pumpWidget(app);
await tester.runAsync(() async {          // real clock inside
  await tester.state<GalleryScreenState>(find.byType(GalleryScreen)).refresh();
});
await tester.pump();
```

Every real-I/O call in the test body — the fixture writes, the cleanup deletes,
the assertions that read files back — goes inside `runAsync` too. A `store()`
called outside it hangs exactly the same way, and it is easy to miss because the
*first* test in the file may not touch I/O at all and therefore passes.

`runAsync` returns `T?`, not `T`. Write `await tester.runAsync(...) ?? []` or
the analyzer flags every call site.

See `references/fake-async-and-real-io.md` for the full pattern, including the
button-callback case that cannot be tested through a tap.

## The fixture must be bigger than the unit the code chunks by

This is the single most productive check when a transfer or batching test
passes but proves nothing: **print the chunk count.** A helper built for tests
that uses the production chunk size turns a "take half, break, resume" test into
a single-chunk transfer, where the interesting path — partial state, resume,
reassembly — never executes at all. The test goes green because one chunk is
both the whole thing and the half.

Make the fixture chunk size a parameter of the test's source helper, and assert
the count you expect:

```dart
final src = ArtworkSource(myPeerId: 'a', myName: 'A', chunkSize: 4 * 1024);
...
expect(prepared.totalChunks, 6);          // 24 КБ / 4 КБ — proves the split
```

The same trap has a mirror form: if the payload is smaller than one chunk, "the
producer streamed everything and the consumer took half" is indistinguishable
from a real interruption, because nothing was ever pending.

## Two deterministic fixtures with the same seed make a security test vacuous

A forgery test that builds the "genuine" manifest and the "attacker" file from
the *same* deterministic generator produces two byte-identical payloads. The
forgery passes verification because it **is** the original — and the test
reports a working defence over a defence that was never exercised.

Give every role its own seed and make it a required parameter, so the collision
is impossible to write:

```dart
List<int> payload(int mb, {required int seed}) => ...   // no default seed
```

Assert the negative explicitly — `progressN == 0` for tampered bytes — rather
than asserting that the happy path still works.

## E2E over real sockets: drain every message type, not just the payload

A receive loop that reads only the data messages and skips the handshake
silently discards everything: the receiver correctly rejects payload with no
prior announcement, and the test blames the protocol. This reads exactly like a
real integration bug, and it has burned a full rewrite of the transfer layer.

```dart
PeerMessage? frame;
try {
  frame = await link.nextOf(announceType, timeout: const Duration(milliseconds: 200));
} on TimeoutException {
  frame = null;
}
if (frame == null) {
  frame = await link.nextOf(payloadType, timeout: const Duration(seconds: 2));
}
if (await receiver.handle(frame)) break;      // assembled
```

Order does not matter to the receiver; handling both kinds does.

## Teardown must not wait for the queue it is abandoning

`dispose()` closes the socket and, in a good implementation, completes pending
waiters. But a test that simulates an interruption leaves undelivered frames in
the queue, and a graceful close can block on them. Bound it:

```dart
Future<void> tearDownLinks() async {
  for (final l in [a, b]) {
    try { await l.dispose().timeout(const Duration(seconds: 2)); } catch (_) {}
  }
  try { await server.stop().timeout(const Duration(seconds: 2)); } catch (_) {}
}
```

A timeout-exceeded teardown is not a finding — an interruption test *wants* an
abrupt end. Anything else is.

## Assertions that belong with an interruption

- progress strictly between 0 and 1 — the whole test is about a partial state
- the exact number of surviving units after the "restart", not merely "> 0"
- byte-equality after the resume, not "the file is non-empty"
- the persisted state is **gone** once the item is complete

## A note on state visible only to the test

Exposing `State` publicly for a test to drive is a deliberate trade: it widens
the surface so the real I/O can be scheduled correctly. Keep it to the loading
contract (`ready`, `refresh`) — do not expose the item list, or the test starts
asserting on a field instead of on what the user sees.

## Checklist

- [ ] Every real-I/O call in the test body is inside `tester.runAsync`
- [ ] The widget's `State` is public and its load is re-triggerable
- [ ] Fixture chunk count asserted, and it is greater than 1
- [ ] Genuine and adversarial fixtures use different seeds
- [ ] The receive loop handles the handshake type
- [ ] Teardown bounded by a timeout
- [ ] Restart test asserts exact surviving count and byte-equality

## Related

`capability-gap-audit` — the same discipline applied to whole codebases: a
module with a full green test suite that the application never instantiates is
`dead`, not `done`.