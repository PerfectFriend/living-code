# Root access & AppArmor on the W420 host

## The one script
All root provisioning goes through `/home/thomas/TorquemadaAGI/scripts/root_setup.sh`, run BY THE USER (`sudo bash …`) — the agent never asks for or types a sudo password in chat/logs, and never `sudo -v` in a background PTY (it blocks on a password that never arrives). The script derives the target account itself (`TARGET_USER` from `SUDO_USER`/`logname`, refusing root/empty) and validates the generated sudoers with `visudo -c` — never hardcode a username in the templates or `chown`.

The script sets up:
- setcap: `cap_net_raw,cap_net_admin+ep` on `/usr/bin/tcpdump`; `cap_net_admin+ep` on `/usr/sbin/nft`.
- `/etc/sudoers.d/w420` NOPASSWD stays MINIMAL — exact path + exact args, wildcards in arguments are rejected by sudoers outright. Passwordless package installs go ONLY through the root helper `/usr/local/sbin/w420-apt-install` (validates package names) — never grant NOPASSWD to a bare `apt-get`/`apt`; `ip` is limited to a fixed subcommand list; WireGuard config push is exactly `/usr/bin/tee /etc/wireguard/w420wg.conf` + `/usr/bin/mkdir /etc/wireguard` (both `wg`/`wg-quick` live in **/usr/bin**, not /usr/sbin). `scripts/root_setup.sh` is the source of truth for the current entry list — read it before assuming an entry exists; the unprivileged path for nft/tcpdump is setcap (above), not sudo.
- Installs `nmap`, `suricata` if missing.
- AppArmor local override `/etc/apparmor.d/local/usr.bin.tcpdump` (permits `owner /home/<user>/.w420/** rwk,`) + `apparmor_parser -r`.

## Rule for new modules
Any module that shells out to a privileged binary must be added to BOTH the sudoers list and (when it needs capabilities without sudo) the setcap list in root_setup.sh, and the user re-runs the script once. Editing the script does not change the live `/etc/sudoers.d/w420` until re-run — verify with `sudo -n <binary> …`.

## tcpdump / AppArmor pitfall
The AppArmor profile `usr.bin.tcpdump` allows file writes ONLY under `/tmp` (even `sudo -n tcpdump -w ~/.w420/x.pcap` fails with "Couldn't change ownership of savefile" / Permission denied). Therefore:
1. `tcpdump … -w /tmp/w420_<pid>.pcap`
2. on exit, `std::fs::copy("/tmp/…", "<pcap_dir>/<name>.pcap")`
3. remove the temp file.
Never point tcpdump directly at `~/.w420`. The AppArmor override in root_setup.sh fixes this at the system level after re-run, but the app-level /tmp workaround must stay — it works regardless.

## Verifying root setup live
- `sudo -n nft list tables` — must succeed with no password prompt.
- `nft -f` apply a throwaway `inet w420_test` table, then delete it — proves atomic apply/revert works unprivileged.
- Capture 3 packets via the /tmp workaround and read them back with `tcpdump -r`.

## sudoers & WireGuard pitfalls (vpn.rs)
- **sudoers forbids wildcards in command arguments** (`wildcards are not allowed in command arguments`) — always write the exact path with exact args, e.g. `/usr/bin/tee /etc/wireguard/w420wg.conf`, never `/usr/bin/tee /etc/wireguard/*`.
- The AppArmor profile for `wg` reads ONLY `/etc/wireguard/` — the app must push its config via `sudo -n tee /etc/wireguard/w420wg.conf` (not write `~/.w420/wg/…` and point wg at it), and add NOPASSWD entries for `tee`/`mkdir` of that exact path.
- `wg setconf` accepts ONLY the pure wg(8) format — wg-quick fields (`Address`, `PostUp`) make it fail. Keep two renderings of the config: the wg-quick file for humans, a stripped copy (drop `Address`/`PostUp`/`Table` lines) for `wg setconf`.
- Bring-up order matters: `ip link add … type wireguard` BEFORE `wg setconf` (setconf fails on a nonexistent interface), then `ip address add`, then `ip link set up`. NAT goes through an nft table (`w420_nat` masquerade), NOT iptables PostUp lines — mixing them double-applies.
- Verify live with `sudo -n wg show all` after each peer add/revoke, not just by reading the config file.
