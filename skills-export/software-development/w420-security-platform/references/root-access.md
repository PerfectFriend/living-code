# Root access & AppArmor on the W420 host

## The one script
All root provisioning goes through `/home/thomas/w420-install/scripts/root_setup.sh`, run BY THE USER (`sudo bash …`) — the agent never asks for or types a sudo password in chat/logs, and never `sudo -v` in a background PTY (it blocks on a password that never arrives).

The script sets up:
- setcap: `cap_net_raw,cap_net_admin+ep` on `/usr/bin/tcpdump`; `cap_net_admin+ep` on `/usr/sbin/nft`.
- `/etc/sudoers.d/w420` NOPASSWD for the agent user: `/usr/sbin/nft`, `/usr/bin/tcpdump`, `/usr/bin/wg`, `/usr/sbin/wg-quick`, `/usr/sbin/ip`, `/usr/bin/apt-get`, `/usr/bin/apt`, `cat /var/log/apt/history.log`.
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
