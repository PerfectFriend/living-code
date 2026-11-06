# Root access & AppArmor on the W420 host

## The one script
All root provisioning goes through `/home/thomas/w420-install/scripts/root_setup.sh`, run BY THE USER (`sudo bash …`) — the agent never asks for or types a sudo password in chat/logs, and never `sudo -v` in a background PTY (it blocks on a password that never arrives).

The script sets up:
- setcap: `cap_net_raw,cap_net_admin+ep` on `/usr/bin/tcpdump`; `cap_net_admin+ep` on `/usr/sbin/nft`.
- `/etc/sudoers.d/w420` NOPASSWD for the agent user: `/usr/sbin/nft`, `/usr/bin/tcpdump`, `/usr/bin/wg`, `/usr/bin/wg-quick` (both live in **/usr/bin**, not /usr/sbin), `/usr/sbin/ip`, `/usr/bin/apt-get`, `/usr/bin/apt`, `/usr/bin/cat /var/log/apt/history.log`, plus the exact-arg entries for WireGuard config push: `/usr/bin/tee /etc/wireguard/w420wg.conf`, `/usr/bin/mkdir /etc/wireguard`.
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
