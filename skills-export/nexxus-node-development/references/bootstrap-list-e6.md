# Signed bootstrap peer list (roadmap E6) — API contract

Module: `crates/nexxus-node/src/bootstrap.rs`. A signed bootstrap list is NOT a central
network owner — it is a locally stored, signature-verified list of bootstrap addresses
with a hard expiry.

## Format

Envelope (what crosses the API): `{"payload": {…}, "sig": "<hex64 ed25519>"}`.

Payload (canonical JSON = sorted keys, compact separators — the signature is over exactly
that string):

```json
{
  "kind": "nexxus-bootstrap/v1",
  "addrs": ["host:port", "…"],
  "issued_unix": 1794659095,
  "expiry_unix": 1797251095,
  "registry_pub": "<hex64 ed25519 verifying key>"
}
```

## Verify rules (`verify_envelope`, applied on BOTH set and get)

- `kind` must equal `nexxus-bootstrap/v1`
- `now_unix < expiry_unix` (expired list is rejected, not just flagged)
- ed25519 signature over the canonical payload with `registry_pub`
- ≤ 64 addrs; each addr non-empty, ≤255 chars, must contain `:`
- storage: meta key `bootstrap:list` in the ChunkStore (JSON envelope)

## API

- `node_bootstrap_set {payload: {…}, sig}` → `{"ok": true, "addrs": N, "expiry_unix": …}`;
  any verify failure → error, nothing is stored. Emits structured event
  `bootstrap.list.accepted` (fields: `addrs`, `expiry_unix` — never any secret).
- `node_bootstrap_get` → `{"bootstrap": {"addrs": […], "issued_unix", "expiry_unix",
  "registry_pub"} | null}` — null when nothing stored; an expired stored list errors on read.

## Signing side (registry, not the node)

`bootstrap::sign_list(&BootstrapList, &SigningKey)` builds the envelope. The node binary
never signs — the fn is `#[allow(dead_code)]` there because `clippy -D warnings` would
otherwise flag it; it is exercised by the unit tests (`sign_verify_roundtrip_and_tamper`,
`store_roundtrip`).

## E2E

`scripts/e2e_smoke.py` covers: `node_bootstrap_set` with a bad signature → error;
`node_bootstrap_get` with nothing valid stored → `bootstrap: null`.
