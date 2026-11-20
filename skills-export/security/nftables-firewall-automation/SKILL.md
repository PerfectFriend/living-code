---
name: nftables-firewall-automation
description: Use when applying nftables firewall rules from app code.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [nftables, firewall, ips, security, root, linux]
---

# nftables firewall automation from application code

## When to Use
Applying/blocking firewall rules programmatically (IDS/IPS, emergency lockdown, IP blocklists) from a Rust/Tauri backend or any Linux app — when rules must cover ALL interfaces at once and survive restarts.

## Atomic apply pattern (the core rule)
Apply rules as ONE batch file so the kernel never sees a half-applied state:
1. `nft delete table inet <name>` — ignore the error (table may not exist).
2. Write the full ruleset to a temp file and run `nft -f <file>` once.
Do NOT `flush chain` + `add chain` — `add chain` fails with "File exists" after a flush; delete-then-recreate in one batch is the clean atomic path.

## Lockout-safe chain skeleton
Every input chain with `policy drop` must allow, in order, BEFORE any drop rule:
`iif "lo" accept`, `ct state established,related accept`, ICMP (v4+v6). Otherwise you cut your own SSH/session. One `inet` table with `hook input`/`hook output` covers all interfaces simultaneously — that is the "all channels at once" mechanism.

## Root handling
`nft` needs root (or cap_net_admin). Preferred path: make it work WITHOUT a password prompt, via a one-time root setup script the user runs themselves (never accept a sudo password in chat/logs):
1. `setcap cap_net_admin+ep /usr/sbin/nft` and `setcap cap_net_raw,cap_net_admin+ep /usr/bin/tcpdump` (tcpdump needs BOTH: raw socket open + net_admin for promisc).
2. `/etc/sudoers.d/<app>`: `<user> ALL=(root) NOPASSWD: /usr/sbin/nft, /usr/bin/tcpdump`; validate with `visudo -c`.
3. App code tries plain `nft …` first (works via cap_net_admin), falls back to `sudo -n nft …`.
If no rights at all: apply fails with "Operation not permitted" — do NOT crash: return `needs_root: true` to the caller, PERSIST the desired state to a JSON file, and re-apply on next start/when rights exist. Keep a `rules_preview(level)` command that returns the ruleset text without touching the kernel.

## Structure
- Pure function `build_rules(level, opts) -> Option<String>` — testable without root (unit-test the generated text: policy drop present, lo/established allowed, C2 ports listed).
- Separate `apply_rules()` that shells out (`nft`, falling back to `sudo -n nft`).
- Store blocked IPs in SQLite and inject them into the ruleset as `ip saddr { ... } drop`.

## Pitfalls
- Parsing `tcpdump` lines: addresses end with a colon (`10.0.0.1.80:`) — `trim_end_matches(':')` before splitting host/port.
- Batch files abort at the first error — so the pre-delete must be a separate invocation whose failure is ignored, not part of the `-f` file.
- Do not use `flush ruleset` — it nukes unrelated tables (docker, libvirt).
- tcpdump started with capabilities drops privileges to a dedicated user BEFORE opening the savefile — pass `-Z <runuser>` or the pcap write fails with Permission denied even in a user-writable directory.
- AppArmor profile `usr.bin.tcpdump` permits pcap writes only under `/tmp` — have tcpdump write to a temp file there and copy it into the app data dir afterwards; for direct writes add a local override `/etc/apparmor.d/local/usr.bin.tcpdump` with `owner /home/<user>/.<app>/** rwk,` and reload the profile.
- `nft list table inet <name>` errors when the table is absent — treat that as "absent", not as a failure, when doing drift checks between desired JSON state and the live ruleset.
- Egress DNS rules must enumerate ONLY the resolver IPs parsed live from `/etc/resolv.conf` (e.g. `ip daddr { <servers> } udp dport 53 accept`) — a blanket `udp dport 53 accept` lets the kernel query ANY host and widens the attack surface; regenerate the rule when resolv.conf changes.
- The sudoers file written by the setup script must use the runtime-derived user (`${SUDO_USER:-$(logname)}`), never a hardcoded login — a hardcoded name breaks installs on any other machine and can leave wrong privileges behind; always validate the file with `visudo -c` after writing.

## References
- `references/lockdown-levels.md` — decision table for tiered lockdown (monitor / alert / emergency + egress_strict) with a ready C2-port list and ruleset skeleton per level.
