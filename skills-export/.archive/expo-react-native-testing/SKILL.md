---
name: expo-react-native-testing
description: "Use when testing an Expo/React Native module."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [expo, react-native, jest, jest-expo, rntl, testing, ci, coverage]
    category: software-development
---

# Expo / React Native module testing

Deliverable for this class of task: a green FULL suite + typecheck + static
gates, run locally with captured output, plus a PR — never a claim without
evidence.

## Setup order (do it in this order)

1. **jest.config.js** — recipe in `references/jest-expo-setup.md`. Two settings
   decide everything else:
   - `testMatch` restricted to `**/__tests__/**/*.test.[jt]s?(x)`. The jest
     default `**/__tests__/**/*.[jt]s?(x)` collects `fixtures.ts` as a suite and
     the whole run dies with "Test suite failed to run".
   - `transformIgnorePatterns` allowing the ESM deps you import (noble, scure,
     pdf-lib, qrcode-generator, ...) — without them jest cannot parse the import.
2. **`__mocks__/` manual mocks** for every native module the component touches
   (secure-store, clipboard, file-system, sharing, document-picker, camera,
   screen-capture). The secure-store mock exposes `__store`/`__reset` for
   assertions and `__set` to inject raw (corrupt) entries — a corrupt-entry test
   is impossible without the raw setter.
3. **CSPRNG polyfill first**: modules calling `randomBytes` import
   `react-native-get-random-values` as the FIRST import, before noble/scure —
   otherwise `getRandomValues` is undefined in the test env.
4. **Coverage gate on the security-critical module**: per-file
   `coverageThreshold` (key = module path glob, not global) at >= 80%, and CI
   runs `jest --coverage`, so the gate is real.

## Writing the tests

- RNTL and fake-timer pitfalls: `references/rntl-pitfalls.md`. Read it before
  debugging an "Unable to find an element" failure.
- Time-dependent state (clipboard auto-clear, lock windows): fake timers /
  `jest.spyOn(Date, 'now')` — assert the boundary (lives at 59 s, clean at 60 s),
  not a midpoint.
- Corrupt/unparseable storage must return a typed failure reason, never throw:
  wrap the read in try/catch AND shape-guard the parsed value (JSON.parse or
  hex-decode of a wrong-shape entry throws deep inside the crypto path).

## Verification discipline

- Run the **FULL suite** before claiming green: a single file in isolation
  passes while the whole run fails (module collisions, shared mock state).
  Fix until `Tests: N passed, N total` and `Suites: ... passed`.
- Capture each verification step to a log file and print its exit code
  (`cmd > /tmp/x.log; echo "exit: $?"`), then grep the FILE. A chain like
  `cmd >/dev/null && echo OK | grep ...` hides which stage died and the grep
  swallows the non-zero exit.
- Static gates for invariants unit tests can't cheaply prove (forbidden storage
  clients, console logging, secret literals): `references/static-invariant-gates.md`.
  **Re-point every path-based grep after a refactor** — a gate naming a file
  silently passes when the code moves out of that file; run gates locally before
  committing, and wire them into CI as the last step.

## Status reporting (user-facing)

- In plan-doc status blocks: checkmark only what ran with evidence; a warning
  marker + reason for deferred or out-of-scope items (e.g. a smoke step that
  belongs to a later epic). Never dress a deferred item as done, and never let
  it read as a regression — "unbuilt/out-of-scope" is not "broken".
