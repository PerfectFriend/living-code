# External audit tiers — free top-model web UIs as protocol input

Why this exists: the owner's rule is to spend paid tokens only where a model is proven, and the same logic applies to review. Gemini, Claude and Grok web tiers give daily free quotas, so a real external audit of the protocol tree can cost zero paid tokens. The audit is a second opinion on the protocol itself — where it breaks, where roles duplicate each other, where a model could talk its way past the gate.

## Capability matrix (measured) — pick the transport before you build the input

| Provider | Follows a repo/raw URL | Reads an attached text file fully | Transport to use |
|---|---|---|---|
| Grok | yes — opens a public repo and reads the files by URL | yes | URL of an auditor-facing mirror |
| Gemini (web) | no — answers "paste the content" and reads no repo page | partial: a 544 KB bundle was read up to ~19 of 61 files | inline text bundle, chunked |
| Claude (web) | no (owner observation) | — | inline bundle, two passes hours apart |

The matrix is a measurement, not a law — re-measure before relying on it. The rule that does not expire: **transport follows the provider's link-following ability, not your preference.** Building a bundle for an auditor that can open a URL wastes the quota; handing a URL to an auditor that cannot fetch it produces an empty audit that looks like a model failure.

## Transport A — auditor-facing public mirror (auditors that follow links)

1. Scan the tree for secrets and drop the directories that carry live keys (`skills-export/`, `scripts/_secrets.py`, journals, `*.env`).
2. Build a one-commit blind snapshot: `git archive HEAD | tar -x -C $tmp`, delete the secret-bearing paths, `git init`, one commit, force-push to a **public** repo.
3. Put the audit brief in the repo root as `AUDIT_REQUEST.md` — what to check (security, correctness, dead/unbuilt/broken, gate-bypass surface, role map), the exact output format, and an accuracy rule: *"cite `file:line` only after opening the file; a wrong line number is worse than none."* Add a README that states what the snapshot is and what was excluded.
4. Verify the repo is really public (`gh repo view OWNER/REPO --json visibility`) — an auditor that answers "the repo seems private" is usually right.
5. Send one message: the repo URL + "read `AUDIT_REQUEST.md` and do the audit". Let the auditor browse the tree itself; it then sees every file, not a truncated bundle.

The mirror is the transport as well as the artefact: a model that can open the link reads the whole repository, and its `file:line` references are checked against the real tree.

## Transport B — inline bundle (auditors that cannot follow links)

1. Concatenate the sources into one text file with `===== FILE: <path> =====` markers between files.
2. Split by that marker into chunks of ~110 KB. One chunk per chat, with the shared brief plus "audit exactly these files; verify line numbers against the attached text".
3. Ask each chunk for a closing "verdict of this part" block, save each answer separately, then merge into one markdown report; keep the per-chunk files as the raw evidence.

## Session lift — authenticated browser session into a headless Chrome

The one hard dependency is a logged-in session; the owner's browser already has one.

1. Electron-style partitions store cookie values in plaintext. Read them straight from the Cookies DB:
   `sqlite3 "file:<partition>/Cookies?mode=ro" "select host_key,name,value,path,expires_utc,is_secure,is_httponly from cookies where host_key like '%<host>%'"`
   Chrome epoch → unix: `unix = (expires_utc - 11644473600000000) / 1e6`.
2. Set them **one by one** with the domain: `agent-browser --session <s> cookies set <name> <value> --domain <host> --path / [--secure] [--expires <unix>]`.
   A cookie file passed in bulk (`cookies set --curl <file>`) silently stores a single bogus cookie — the page then looks logged out while every command reports success.
3. Keep the Cloudflare clearance cookie (`cf_clearance`) when the target is behind Cloudflare, or the browser is challenged instead of logged in.
4. Launch Chrome with third-party cookies allowed, otherwise Google answers `CookieMismatch`: `--disable-features=ThirdPartyStoragePartitioning,TrackingProtection3pcd,IsolateOrigins,site-per-process --test-third-party-cookie-phaseout=0`.
5. One Chrome per provider: separate `--remote-debugging-port`, `--user-data-dir` and `agent-browser --session` name, so a second provider cannot disturb a running audit.

## Reading the answer back

- `document.body.innerText` mixes the sidebar, the echo of your own prompt and UI chips with the answer. Take the longest block inside the main column, not the whole body.
- Cut the junk by anchoring on **the first line of the real answer** (e.g. the verdict's opening sentence). Cutting on a phrase that also appears in the prompt echo keeps the echo — and the format list the prompt contains is exactly such a phrase.
- Verify what you published through the API (`gh api repos/OWNER/REPO/contents/<path>` → base64), not through `raw.githubusercontent.com`: the raw host serves a cached copy for a while after the push.
- Never let a later empty write overwrite a good answer: write to a temp file, publish only when the body is non-empty, and keep the salvaged copy. A chunk runner that writes on every exit path will replace a 16 KB answer with a 104-byte header.
- End the poll on **response-length stability** (3 unchanged reads). Gating on a "stop generating" button selector is unreliable — a hidden or stale button matches forever and the poll never ends.

## Findings are evidence

- Re-verify every P0/P1 against the live tree before acting on it. Line accuracy differs sharply between tiers: one audit's `file:line` references matched the code, another's cited lines where no such code was.
- The audit never writes a verdict. Only the deterministic gate may release; an external report is mapped to graph nodes and mutations as evidence.
- Three audits are a sample, not a consensus. A finding enters the graph when it survives cross-checking or reproduces.
- Respect the quota shape: free daily limits mean one audit per account per day, and Claude may need two passes — schedule the collection as a separate stage instead of retrying in a loop.

## Artefacts already in the repo

- `prompts/cloud_audit_prompt.md` — the audit brief: security, correctness (races, swallowed exceptions, state lost on kill), dead/unbuilt/broken classification, "can a model bypass the gate", role map, and a P0/P1/P2 defect table with `file:line`.
- `scripts/cloud_audit.py` — browser-side driver that attaches the archive to the provider's file input via CDP and types the prompt.
- `scripts/cloud_audit_session.py` — one-command flow: launch Chrome with the right flags, lift the cookies from the partition, set them per cookie, upload, prompt, poll, save.
- `scripts/gemini_chunked_audit.py` — chunked coverage for auditors that cannot follow links: split the bundle, one chat per chunk, per-chunk answers saved for merging.
- `state/free_capability.json` — measured capability of the free Nous tier (what the free tier can and cannot do) and the reason the training phase stays free.

The live auditor-facing mirror of the protocol tree (public, one blind commit, `AUDIT_REQUEST.md` in the root, published audits under `docs/audits/`): `https://github.com/DarkPushkin/livingcode-audit`. Regenerate it from the private tree with the snapshot recipe in `github-auth` → `references/public-mirror-publication.md` before each new audit round.
