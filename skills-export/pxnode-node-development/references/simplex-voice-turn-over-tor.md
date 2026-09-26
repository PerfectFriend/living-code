# PXNode — SimpleX Voice/Video Calls via TURN over Tor

SimpleX audio/video calls are **WebRTC**. By default the client sets
"Always use relay" ON, so media is relayed through a **TURN** server (to hide
IPs). The SMP server only carries the call *signaling* (the incoming-call
notification) — that's why a call can RING but never CONNECT: signaling works,
media has no reachable TURN.

## HARD RULE (user directive 2026-08-26)
**Everything on PXNode is reached THROUGH Tor hidden services. Do NOT set up
router port-forwarding / public-IP exposure for any service.** smp, xftp, and
now TURN all live as onion hidden services. If a service "needs ports open on
the router", you are doing it wrong — add a `HiddenServicePort` mapping
instead.

## Architecture for calls
```
client A ──SMP onion──> signaling ──SMP onion──> client B   (rings OK)
client A ──WebRTC/TURN──> coturn onion ──> client B          (media)
```
coturn is container `ParanoidX-coturn` (already in docker-compose). It must:
- listen **localhost only** (Tor proxies the onion → 127.0.0.1),
- be **TCP-only** (Tor is TCP; do NOT require UDP for the relay address),
- carry a fixed long-term cred for easy client entry.

## coturn config (`docker/coturn/turnserver.conf`)
```
listening-port=3478
tls-listening-port=5349
fingerprint
lt-cred-mech
user=pxnode:ParanoidX-TURN-2026
realm=ParanoidX.local
cert=/etc/coturn/turn_cert.pem
pkey=/etc/coturn/turn_key.pem
cipher-list=DEFAULT
listening-ip=127.0.0.1
tls-listening-ip=127.0.0.1
no-udp
min-port=49152
max-port=65535
log-file=stdout
```
Do NOT add `alt-tls-listening-port=443` (443 is held by icecast/dashboard on
this host → bind conflict, container dies at start). Do NOT add `external-ip`
or publish UDP — neither is reachable/needed over Tor.

## docker-compose ports (localhost only)
```yaml
ports:
  - "127.0.0.1:3478:3478/tcp"
  - "127.0.0.1:5349:5349/tcp"
```
Remove any `depends_on: [tor]` from the coturn service — it triggers a
container-name conflict (`/ParanoidX-tor is already in use`) when you
`--force-recreate`, which then aborts the whole compose up and leaves coturn
un-recreated. Tor is already up independently; coturn does not need it at
container-start.

## torrc-server hidden service (add to `tor/torrc-server`)
```
HiddenServiceDir /home/thomas/.local/share/ParanoidX/tor/hidden_services/turn
HiddenServicePort 3478 127.0.0.1:3478
HiddenServicePort 5349 127.0.0.1:5349
```
`mkdir -p` that dir and `chmod 700` it (tor refuses to start HS dirs at 775,
same trap as the xftp/auditor dirs). Then `systemctl --user restart
paranoidx-tor-server` to generate `turn/hostname`.

## Client setup (BOTH devices)
Settings → Network & servers → **WebRTC ICE servers** → toggle "Configure ICE
servers" → paste one server per line:
```
turn:pxnode:ParanoidX-TURN-2026@<turn-onion>.onion:3478?transport=tcp
turns:pxnode:ParanoidX-TURN-2026@<turn-onion>.onion:5349?transport=tcp
```
(`<turn-onion>` = contents of `.../hidden_services/turn/hostname`.)
Also in Audio & Video calls keep **Always use relay** ON.

## docker-operations caution
- `docker compose up -d coturn` does NOT recreate an already-`Up` container —
  ports/config changes won't apply. Either `docker rm -f ParanoidX-coturn`
  first, or `docker compose up -d --force-recreate` (but see the depends_on
  conflict above).
- Hammering `docker logs` / `docker exec` in a tight loop can wedge the docker
  daemon on this host (per-container inspect/logs time out while `docker ps`
  still answers). If that happens, a `sudo systemctl restart docker` clears it
  — but that kills ALL containers, so coordinate with the user first.
