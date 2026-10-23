# Auditing code adopted from diverged branches or a stale dirty tree

Recovered code runs only against the codebase it was written for. Work
through this list per file before committing anything.

## Provenance first

Ask what the file claims about itself and check each claim against HEAD:

| Claim in the code | Verify with | Fails as |
|---|---|---|
| a port/host literal | `grep -rn '<port>'` across all config surfaces; check which `.env` the settings object actually reads | silent — no call reaches the server |
| `localStorage.getItem('<key>')` | `grep -rhoE "localStorage.getItem\('[a-z_]+'\)" src/ \| sort -u` — copy the key that dominates, not the plausible one | silent — socket never authenticates |
| an API client method | read the class; does the method exist, or was it replaced by a named helper? Does the helper already unwrap `.data`? | type error, or a double-unwrap that yields `undefined` |
| a response field | check the **backend** schema, not just the frontend type | renders a permanent placeholder |
| an inlined URL builder | is there a shared hook for this already? | duplicate logic, drifts from the hook |
| an import from a sibling file | does that file still export it? | build error |

## Then: does it actually work

1. Install/restore the file(s).
2. Wire the integration points: route entry, lazy import, parent render,
   sidebar/nav link. Restored UI is usually orphaned — the wiring is the part
   that was lost, not the page.
3. Give new user-facing strings i18n keys in **every** locale, then re-run the
   key-parity check across all locales. A page showing raw keys is unfinished.
4. Run the strictest available gate. A bundler alone is not enough: esbuild
   strips types without checking them, so `vite build` can pass on code that
   references a method that does not exist. Run `tsc -b` / `mypy` / the test
   suite too.
5. Re-read the first error after fixing a batch — a single bad edit creates a
   cascade.

## Before commit

- Secret scan the staged diff only, not the working tree:
  ```bash
  git diff --cached | grep -nE '^\+.*(BEGIN [A-Z ]*PRIVATE KEY|[0-9]{8,10}:[A-Za-z0-9_-]{30,})'
  ```
  Field *names* like `local_key` are not secrets; printed *values* are. Check
  before flagging.
- Confirm no binary dumps, `.env`, or key material are staged:
  ```bash
  git diff --cached --name-only | grep -iE '\.pem$|\.env$|keys/|\.db|\.pt$'
  ```
- Write the commit message for the code, not the retrieval. Say what was
  broken on adoption and what it does now — the diff alone will not show that
  the port/token/method bugs were there.
