# Packaging W420 as an OS-level install (Phase 16 shape)

Tree: `packaging/deb/` (DEBIAN control/postinst/prerm + `lib/systemd/system/w420.service` + `usr/share/applications/w420.desktop` + `opt/w420/` staging), `packaging/w420.spec`, `packaging/iso/preseed.cfg` + `boot/grub/grub.cfg`. Build scripts in `scripts/`: `build_deb.sh`, `build_rpm.sh`, `build_iso.sh`, `luks_setup.sh`, `w420-update.sh`.

## Recipe
1. **.deb**: stage the release binary (`/home/thomas/build/cache/cargo-target/release/w420`), `app/dist/`, `binaries/` sidecars, `root_setup.sh`, tts-server into `packaging/deb/opt/w420/`; `dpkg-deb --build packaging/deb packaging/w420_<ver>_<arch>.deb`. postinst: `systemctl daemon-reload && systemctl enable w420.service`, run `root_setup.sh`, `mkdir ~/.w420` (700) per user. Dependencies (nmap, suricata, wireguard-tools, nftables, tcpdump, openssl, sqlite3, espeak-ng) go in `Depends:` — that IS the "preinstalled tools" requirement.
2. **systemd unit**: `Restart=on-failure`, `MemoryMax`/`CPUQuota`, `PrivateTmp`, `ReadWritePaths=/home /root/.w420 /var/log/w420 /tmp`, capabilities `CAP_NET_ADMIN CAP_NET_RAW` for nft/wg/tcpdump. Verify syntax with `systemd-analyze verify <unit>` — "Command … not executable" on a dev box is expected (binary appears only after install), everything else must be clean.
3. **.rpm**: spec with Source0 tarball (binary+dist+unit+desktop), `%post` enables the service; `build_rpm.sh` drives rpmbuild under `packaging/rpmbuild` (needs `apt install rpm` on Ubuntu).
4. **ISO**: `build_iso.sh` extracts a base Ubuntu ISO with `xorriso -osirrox`, drops `w420.deb` + `preseed.cfg` + `nocloud/user-data` (autoinstall late-commands `dpkg -i` the deb and enable the service), replaces `boot/grub/grub.cfg`, rebuilds with `xorriso -as mkisofs`. Full-disk encryption is in preseed: `partman-auto/method string crypto` + LVM recipe (LUKS2 root+swap) — it wipes the whole disk, that is the point.
5. **LUKS manually**: `luks_setup.sh /dev/sdXN` → `cryptsetup luksFormat --type luks2` → `luksOpen` → `mkfs.ext4` → mount + entries in `/etc/crypttab` and `/etc/fstab`.
6. **OS updates**: `w420-update.sh` runs `sudo -n apt-get update/upgrade` via the NOPASSWD sudoers — that is the app's own update channel; `--check` only counts pending upgrades (`apt-get -s upgrade | grep -c '^Inst '`).

## Verification (real commands, real output)
- `bash -n` every script and the DEBIAN maintainer scripts.
- `dpkg-deb -c <deb>` — must list `/opt/w420/w420` (the ~48 MB binary), the unit, the desktop file, root_setup.sh. Redirect to a file before piping to `head`/`grep`: `dpkg-deb -c … | head` kills dpkg-deb with Broken pipe.
- `systemd-analyze verify packaging/deb/lib/systemd/system/w420.service`.
- `./scripts/w420-update.sh --check` — must print a count via NOPASSWD apt.
- After ANY `app/dist` change, rebuild ALL artifacts and verify the payload inside: `dpkg-deb -c packaging/w420_*.deb | grep <new-js-file>` must list it; `dpkg-deb -c … | grep -c 'dist/dist'` must be 0. Staging dirs (`opt/w420/dist`, `opt/w420/tts-server`) are `rm -rf`'d by build_deb.sh before `cp -r` — never copy into dirty staging, a nested `dist/dist` ships in the .deb.
- Full ISO build downloads a ~2 GB base ISO — pass a local base instead to skip the download: `build_iso.sh /path/to/base.iso packaging/w420_1.0.0_amd64.deb`; verify result with `file packaging/w420-os-*.iso` (must say "bootable"). Build the ISO workdir on nvme, not /tmp (tmpfs fills up).

## Autostart (while the user keeps it disabled during development)
- The desktop autostart entry lives in `~/.config/autostart` (two variants were shipped: `w420.desktop` + a stale legacy name). Removing app autostart means deleting BOTH `.desktop` files AND checking `systemctl --user is-active app-w420@autostart.service` — the systemd-xdg generator mirrors XDG autostart into user units, so the entry silently regenerates from `/etc/xdg/autostart` or a package-shipped file until its source is gone.
- The tray toggle is a runtime switch, not the install state — leaving it in the UI is fine, but packaging/install steps must NOT ship an autostart `.desktop` into `/etc/xdg/autostart`, or a reinstall re-enables what the user disabled. Re-add only when the user asks to restore it after development ends.
