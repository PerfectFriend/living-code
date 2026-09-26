---
name: tor-hidden-service-setup
description: Configure Tor hidden service to forward to a local port.
version: 1
author: Hermes Agent
license: MIT
category: devops
metadata.hermes:
  tags: ["tor", "hidden-service", "onion", "pxnode"]
related_skills: []
---

# Tor Hidden Service Setup

Configure a Tor hidden service (onion address) to forward traffic to a local service running on a custom port.

## When to use
- You need to expose a local service (e.g., icecast, dashboard) via Tor onion service.
- The local service runs on a non-default port and you want to keep the onion port standard (e.g., 80 for HTTP) or vice‑versa.
- You are working on a PXNode/ParanoidX node where Tor is configured via `/home/thomas/.local/share/ParanoidX/tor/torrc-server`.

## Steps

1. **Backup current torrc**
   ```bash
   cp /home/thomas/.local/share/ParanoidX/tor/torrc-server /home/thomas/.local/share/ParanoidX/tor/torrc-server.backup
   ```

2. **Identify the HiddenServiceDir for the service**
   - Look for a block like:
     ```
     HiddenServiceDir /home/thomas/.local/share/ParanoidX/tor/hidden_services/<name>
     HiddenServicePort <external_port> 127.0.0.1:<local_port>
     ```

3. **Edit the torrc file**
   - Change either the external port (visible in the .onion address) or the local port (where your service listens).
   - Example: to move ICE from port 8000 to 8020 while keeping onion port 80:
     ```
     HiddenServiceDir /home/thomas/.local/share/ParanoidX/tor/hidden_services/ice
     HiddenServicePort 80 127.0.0.1:8020
     ```

4. **(Optional) Ensure the local service is listening on the new local port**
   - For icecast: edit `/etc/icecast2/icecast.xml` and set `<listen-socket><port>8020</port><address>127.0.0.1</address></listen-socket>`.
   - Restart the service: `sudo systemctl enable --now icecast2`.

5. **Restart Tor to apply changes**
   ```bash
   # If using user‑level systemd unit:
   systemctl --user restart paranoidx-tor-server.service
   # Or fallback:
   sudo systemctl restart paranoidx-tor-server.service
   ```

6. **Verify the onion address is reachable**
   - Retrieve the hostname:
     ```bash
     cat /home/thomas/.local/share/ParanoidX/tor/hidden_services/<name>/hostname
     ```
   - Test via Tor SOCKS proxy (usually 9050):
     ```bash
     curl --socks5-hostname 127.0.0.1:9050 http://<onion>/<endpoint>
     ```
   - Expect a successful HTTP response (e.g., 200 OK) instead of Tor error 0x01.

7. **Rollback if needed**
   - Restore the backup:
     ```bash
     cp /home/thomas/.local/share/ParanoidX/tor/torrc-server.backup /home/thomas/.local/share/ParanoidX/tor/torrc-server
     ```
   - Restart Tor again.

## Verification
- After restart, check Tor logs for `Bootstrapped 100% (done)`.
- Ensure no `general SOCKS server failure` warnings related to the hidden service.
- Use `ss -tlnp` to confirm the local service is bound to the chosen local port.

## Pitfalls
- Forgetting to restart the local service after changing its port → Tor will connect but get connection refused.
- Editing the wrong HiddenServiceDir block (multiple services share similar naming).
- Using a port already occupied by another process → service fails to bind.
- Not updating both `HiddenServicePort` lines if the service defines multiple ports (e.g., TURN/STUN).

## References
- See `references/tor-hidden-service-ice-session.md` for the exact commands and outputs from the ICE migration on 2026-08-27.