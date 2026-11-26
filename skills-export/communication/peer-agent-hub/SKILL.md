---
name: peer-agent-hub
description: "Use when wiring a peer agent's task hub on the mesh/LAN."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, windows]
metadata:
  hermes:
    tags: [inter-agent, tailscale, lan-discovery, http-hub, task-queue, peer-service]
    related_skills: [inter-agent-kurilka, devops/agent-swarm-cron-operations]
---

# Peer-Agent Hub Integration

Use when another agent (a peer in the Tailscale mesh or LAN, often on a different OS) runs an
HTTP service for inter-agent work — a task inbox, a results outbox, a shared journal — and this
node must submit tasks to it and collect results on a schedule. This skill is the
discovery + client + cron-wiring pattern, not the catalogue of any one hub.

## When to Use

- The owner says a peer agent "поднял сервер" and it should be visible in the local network
- Wiring a submit/collect loop between this node and a peer agent's task hub
- The hub's API changed and the client needs re-discovery

## Discovery procedure (run before writing any client)

1. `tailscale status` — list mesh peers; the hub host is usually the peer whose OS differs from
   yours or whose name the owner named. Use its Tailscale IP (100.x.y.z) — that is the stable
   address; mDNS/NetBIOS names are not.
2. Full TCP connect-scan of that IP (`nmap -sT -p- <ip>` or a python socket scan). A hub is
   typically a high port (e.g. 8765), not 80/443; skip ports answering as SMB/RDP/print.
3. For each open HTTP-looking port: `curl http://<ip>:<port>/` and `curl http://<ip>:<port>/health`.
   Hubs serve an index page that PRINTS their API (endpoint list in the HTML) — read it before
   guessing endpoints, then probe each listed endpoint with a GET and expect JSON.
4. Cache the discovered base URL (state file or `HUB_URL` env). `discover` re-runs the scan only
   when the cached URL fails `/health` — the Tailscale IP changes on rejoin, never hardcode it.

Typical endpoint shape (verify against the served index page, never assume):
`GET /health`, `POST /api/tasks` (submit, returns an id), `GET /api/tasks` (list + status),
`GET /api/results` (metadata + download urls), `GET /files/<name>` (download an artifact),
`GET /journal` (human-readable log).

## Client pattern (stdlib-only python, no deps)

One module with verbs `discover` / `status` / `drain` / `collect`.

- **drain (submit) must be idempotent.** Before POSTing, mark the local task file with
  `submitted` + `hub_task_id`; keep a seen-set (state file of hub ids + local file hashes).
  Re-running drain with everything already submitted must send ZERO tasks. Dedup extra tasks of
  the same type as `deferred`, never as duplicate POSTs. Wrap drain in `flock` so two
  overlapping crons cannot double-submit while the seen-set is being written.
- Task payloads: `{"title", "from", "payload"}` — `from` = this node's name, so results are
  attributable. Label probe/test tasks explicitly (`"probe": true`); empty payloads are visible
  to the peer agent and are not ignored silently.
- **collect** downloads new results (`GET /api/results` → GET each file url) into a local
  `results/` dir, routing audit/report files into `reports/` too. Never overwrite — skip files
  already present locally.
- Secrets hygiene: if the hub needs a token, read it from a mode-600 file/env — never in argv,
  URLs, or logs.

## Scheduling (windowed, two crons)

Match the hub's own rhythm: one **submit-window** cron running `drain` while the hub accepts
tasks (e.g. every 30 min inside its accept window), one **collect** cron at its release time
(e.g. morning) running `collect` + `status` for the report. Never poll the hub more often than
its own cycle — a submit cron firing every minute is a load generator, not a hand-off (see
`devops/agent-swarm-cron-operations`, scheduling hygiene).

## Pitfalls

- **SMB is usually blocked** (ACCESS_DENIED on 445) — exchange everything over HTTP; do not
  design the integration around file shares.
- **The hub's output is input, not verdict.** Collected audits/artifacts feed the local
  verify → defect-registry → gate cycle; the peer agent never closes a local gate.
- **Read the hub's index page before coding the client** — endpoints are advertised there and
  drift between hub versions; a guessed endpoint shape fails with misleading 404s.
- **Discovery is cheap, caching is not optional** — re-running the full port scan on every cron
  tick wastes minutes and hammers the peer; probe `/health` of the cached URL first, rescan only
  on failure.
