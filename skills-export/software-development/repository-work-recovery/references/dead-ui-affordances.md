# Finding affordances that lead nowhere

An inline button, menu entry, or form control whose handler is missing is
the hardest class of dead code to catch: no exception, no failed assertion,
no log line. The user sees the app stop responding and nothing anywhere
records an error. It survives review because nothing in the type system
connects a thing that *emits* a target to a thing that *consumes* it.

This applies to any emit/consume pair: Telegram `callback_data` ↔ router
branch, HTML `onClick` ↔ handler, client method ↔ call site, i18n key ↔
locale entry.

## Naive diffing over-reports badly

The obvious method — collect every emitted target, collect every compared
string, diff — reported 21 dead buttons where only 3 were real. All 18 false
positives came from mismatched *dispatch shapes*:

| Dispatch style | Naive extraction sees |
|---|---|
| `elif data == "notifier:test:"` | prefix `notifier:test:` |
| `elif data.startswith("notifier:type:")` | prefix `notifier:type:` |
| `elif data in ("a", "b")` | nothing at all |
| `if data == "menu:main"` (first branch, no `elif`) | nothing at all |

Prefix-set diffing misses tuple comparisons entirely and misses the leading
`if` of a chain. Conversely, normalising both sides to a bare prefix collapses
`color:set:red` and `color:set:blue` into one entry that then *looks*
unrouted even though `startswith("color:set:")` catches both.

**Rule: test the concrete emitted value against the real comparison sets —
exact match OR `startswith` against any literal. Never reduce either side to
a prefix before comparing.** Iterate values; do not compare value-sets.

## Read every candidate before reporting it

All 18 false positives died on inspection — the handler was present, just
shaped differently than the extractor modelled. All 3 real ones shared a
tell: **the builder already existed and was never called from anywhere**,
meaning the feature was written and only the wiring was missed. That is
worth calling out separately, because "implemented but unreachable" reads
very differently in a report than "never implemented".

## Turn it into a gate, and prove the gate

A test that compares emitted callbacks against router comparisons makes the
next one a CI failure instead of a support ticket. **Prove the test can
fail**: rename one routed callback, confirm red, restore, confirm green. A
guard never seen failing is indistinguishable from a guard that cannot fail.

Cheap static analysis is not enough on its own — run the real typechecker
and the real test suite. A bundler will happily ship a button wired to a
method that was never defined.
