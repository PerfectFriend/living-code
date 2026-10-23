# Multi-host test bed over a private overlay network

For validating a P2P app on several real machines (weak laptops + a strong host)
before trusting it on unknown hardware. The point of the bed is that weak hosts
expose what powerful hosts hide.

## Order of operations — do NOT skip the probes

1. **Inventory the network, don't assume it.**
   `tailscale status` (peers, online/offline) · `tailscale ping <host>` (real
   path, incl. latency and whether it leaves via a relay).
   A peer that pings fine can still refuse TCP — ping proves the tunnel, not the
   service.

2. **Check the local IPv4 is actually on the interface.**
   ```
   tailscale ip -4          # what the control plane believes
   ip -4 addr show tailscale0   # what the kernel has
   ```
   If the CLI reports `100.x.y.z` but the interface has no `inet` line, incoming
   connections will never arrive even though `WantRunning: true` and peers see
   you. Symptom: `curl http://100.x.y.z:PORT` hangs, `curl http://127.0.0.1:PORT`
   answers instantly. Fix on the host: `sudo tailscale down && sudo tailscale up`.
   **Verify with both commands above — a green `tailscale status` is not proof.**

3. **Check remote SSH before promising automation.**
   `ssh -o BatchMode=yes -o ConnectTimeout=4 <host> hostname` per host.
   Distinguish `Connection refused` (sshd down / wrong port) from `timed out`
   (host offline, or the local IP problem in step 2). Without a working path to
   every host, no amount of agent capability installs anything — say so plainly
   and hand over the exact commands.

4. **Decide the transport by measuring secure context, not by reasoning.**
   Run `scripts/probe-secure-context.cjs` in the app's real runtime. `crypto.subtle`
   exists only in a secure context; any WebCrypto-based feature (identity keys,
   ECDH, signatures) throws without it. Loopback is always secure. A bare private
   IP over HTTP generally is not — measure, because this drives the whole topology.

5. **Prefer network-native HTTPS over a hand-rolled tunnel.**
   On Tailscale, `tailscale cert <magicdns-name>` yields a real publicly-trusted
   cert for `*.ts.net` — that gives a secure context, a resolvable name, and
   removes the need for a public IP for any media-fetch requirement. It needs
   HTTPS certificates enabled in the tailnet admin console; if disabled, the CLI
   says so explicitly. Self-signed certs also work for a test bed but every host
   must trust them, so prefer the tailnet path when available.

## End-to-end tests that actually test something

A cross-host replication test is only as good as its weakest assumption. Three
ways these go vacuous, each of which produced a green suite over broken code:

- **Identical seeds on both sides of a substitution test.** Generating the
  "real" and the "substituted" payload from the same seed makes them byte-equal,
  so the substitution never happens and the assertion passes on nothing. Distinct
  seeds, plus one known-answer vector (SHA-256 of `"abc"`) so a broken hash
  implementation cannot make the whole suite green.
- **Reading a subset of the protocol.** Draining only the data frames and
  skipping the announce frame makes the receiver reject everything — the test
  fails on correct behaviour. Read the stream the way the real receiver does:
  every message type the protocol defines, in whatever order it arrives.
- **Simulating an interruption the code never had.** A "dropped connection" test
  that still sends every chunk tests nothing about recovery; the missing piece is
  the whole point. Either actually withhold the frames or drop the claim.

## Reporting rules for this class of task

- Separate **measured** facts from **planned** steps, and label them. The user
  needs to know which blockers they must clear versus what the agent will do.
- Never present a plan as validation. "HTTPS is the right answer" is a claim;
  "loopback returns `isSecureContext: true`, the private IP hangs" is evidence.
- State explicitly which steps need the human and why (no sudo, no account
  ownership, App Review). Do not imply the agent can reach them.
- A weak host failing to build is a *result*, not a problem to route around —
  that is exactly the signal the bed exists to produce.

## Host-class notes

- Windows hosts are fine as P2P nodes but poor as build hosts. Ship a prebuilt
  package (or use WSL) so the bed tests the network, not the Node toolchain.
- RTT over a relayed path is normal for remote hosts and is useful signal: it
  exercises the same code path as a slow real network.
