# Lockdown levels: decision table for app-driven firewall states

One `inet` table (e.g. `w420_em`) with `hook input`/`hook output` covers all interfaces at once.
Apply per level as ONE batch file (`nft -f`), preceded by a separate ignored-error `nft delete table`
(see SKILL.md atomic-apply rule). Keep a pure `build_rules(level, opts) -> Option<String>` so the
generated text is unit-testable without root, and a `rules_preview` command for the UI.

| Level | input policy | input allows | extra drops | output policy | Use when |
|---|---|---|---|---|---|
| `monitor` | table deleted entirely | — | — | — | normal operation, no filtering |
| `alert` | accept | lo, established/related | tcp+udp dport C2 list; `ip saddr {blocked from IDS db}` | accept | suspicious traffic, known-bad IPs |
| `emergency` | **drop** | lo, `ct state established,related`, icmp v4+v6 — BEFORE any drop rule | everything else | accept, or drop if `egress_strict` | active incident / lockdown |
| `emergency` + `egress_strict` | drop (as above) | as above | — | **drop**, allow only lo, established, udp/tcp 53, tcp {80,443} | full isolation, updates/DNS only |

Ready C2/botnet port list for `alert`: `1234, 4444, 5555, 6666, 7777, 9001, 31337, 12345, 27374`.

Rules:
- Persist the desired level in a JSON state file even when the apply fails with
  "Operation not permitted" — return `needs_root: true`, re-apply on next start / when rights exist.
- Never let `policy drop` outrank the lockout-safe skeleton (lo + established + ICMP), or you cut your own SSH.
- Blocked IPs live in SQLite; inject them into the alert ruleset as `ip saddr { ... } drop`.
