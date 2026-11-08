# Host service map — verify live with systemctl before acting

| App | System units (autostart via) | User units (thomas) | Other mechanisms | Desktop launch | Manual start |
|---|---|---|---|---|---|
| NeXXuS | — | nexxus-monitor.service (graphical-session.target.wants; ExecStart=nexxus-desktop, spawns nexxusd child, KillMode=process) | — | ~/Desktop/NeXXus-Node-Monitor.desktop (nexxusd + nexxus-desktop from ~/build/cache/cargo-target-nexxus/release/) | click icon, or `systemctl --user start nexxus-monitor` |
| PXNode / ParanoidX | ParanoidX.target (multi-user.target.wants) + ParanoidX-{admin-bot,bridge,dashboard,poet-bot,royal-bot}.service (target.wants) + ParanoidX-post-reboot-restore.service (multi-user.target.wants; script runs docker compose up + nohup xray + bots) | node-monitor.service (graphical-session), paranoidx-vless-server.service (default.target, xray VLESS) | user pxnode may have linger=yes (user@1002); docker containers ParanoidX-tor/coturn/xftp/smp from the compose dir in /home/pxnode/ParanoidX/docker | ~/Desktop/Монитор ноды.desktop (toggles node-monitor), Нода Острова.desktop (xdg-open :8080), PXNode-launch.desktop (pkexec ~/bin/pxnode-start.sh) | ~/bin/pxnode-start.sh: `systemctl start ParanoidX.target` + `docker compose up -d` in the compose dir |
| lemonade | lemonade-server.service (multi-user.target.wants, /usr/bin/lemond, User=lemonade); snap.lemonade-server.daemon stays disabled; snap-lemonade-*.mount are mounts, not services | — | snap keeps its own HF cache under /var/snap/lemonade-server/common/.cache | lemonade-web-app.desktop in ~/.local/share/applications | `sudo systemctl start lemonade-server` |
| W420 | — | w420.desktop + Windows420.desktop in ~/.config/autostart (XDG autostart) | — | ~/Desktop/w420.desktop | click icon |

Notes:
- simplex-node.service exists but stays disabled.
- ParanoidX services run as User=pxnode but are system units — they do not need the pxnode user session/linger.
- Root-only dirs (/var/lib/lemonade, /root) are unreadable without sudo — say so when a scan cannot cover them.
