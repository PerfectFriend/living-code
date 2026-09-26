# Onion hidden-service key persistence (PXNode / ParanoidX)

## The bug class
Tor control-port service creation with `ADD_ONION NEW:BEST` generates a NEW
key every call. If a node re-registers its hidden services this way on every
start, all .onion addresses rotate on each restart → every client contact link
(SimpleX `smp://<cert-hash>@<onion>:port`) dies silently.

## Fix pattern (implemented in internal/transport/tor/tor.go)
1. Before ADD_ONION, read `<dataDir>/tor/hidden_services/<name>/private_key`.
   - Exists → send `ADD_ONION ED25519-V3:<blob> Port=..,TargetPort=.. Version=3`
     (key spec format is `TYPE:base64blob`, detect by presence of `:`).
   - Missing → `NEW:BEST` (first creation only).
2. After a successful ADD_ONION (`250` response), persist:
   - private_key → 0600
   - hostname (ServiceID + ".onion") → 0644 so GetOnionAddress() works immediately.
3. Two coexisting mechanisms, both valid:
   - torrc `HiddenServiceDir` → Tor itself reuses native files
     (`hs_ed25519_secret_key`, `hostname`) in that directory.
   - Control-port ADD_ONION → must reuse the saved key blob (the fix above).

## Client impact of address rotation
- SMP: all client contact links break instantly (bound to cert hash + onion).
- XFTP: file invites break.
- dashboard/ice/auditor: owner gets a new hostname silently.
One restart = full client-base outage requiring manual re-invites.

## Verification idea (not yet written)
Round-trip test: register service → capture ServiceID → restart TorService →
assert same ServiceID. Needs a real tor binary; unit-level coverage would mock
the control connection.

# Hardcoded install paths (PXNode)
Never hardcode `/home/<user>/<Project>` inside Go source. Found and fixed in
main.go (9 ServeFile/http.Dir paths), status.go, health.go, README,
SUDO-WHITELIST.md. Correct patterns:
- dashboard assets/pages → relative `http.Dir("dashboard/...")` resolved from cwd.
- docker config dirs → `findDockerDir()`: env PX_DOCKER_DIR → exe-relative → cwd fallback.
- docs → `<путь-установки>` placeholder.
