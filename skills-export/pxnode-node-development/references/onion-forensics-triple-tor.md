# Onion forensics: triple-tor incident + port-owner identification (2026-08-26)

Session where the node "was broken" for a day: all onion reachability tests
returned `tor code 0x01` while the chain itself was green. Root cause was a
stack of three independent problems. This file is the forensic playbook.

## Symptom → cause ladder

| Symptom | Likely cause | Check |
|---|---|---|
| `0x01` on ALL onion dials, chain green | :9050 owned by a DIFFERENT tor instance | inode scan below |
| `0x05` (refused) on one service | onion mapped to a local port nobody listens on | `ss -tlnp`, compare torrc HiddenServicePort targets |
| tor unit `activating (auto-restart)` loop | config validation failure — read journalctl, not just status | `journalctl --user -u paranoidx-tor-server -n 20` |
| "Failed to configure rendezvous options" | hidden_service dir perms ≠ 700 (e.g. 775 after a copy) | `stat -c "%a" hidden_services/*/` |
| "Failed to bind one of the listener ports" | another daemon owns SocksPort/ControlPort/DNSPort | see owner scan below; system `tor@default` is the usual suspect |
| bootstrap 100% but every dial times out, no 0x01 | tor has `Socks5Proxy 127.0.0.1:10815` and the chain is DOWN — fail-closed by design | `ss -tlnp | grep 10815`; check vpnchain supervisor logs |

## Who owns this port? (the reliable scan)

`ss -tlnp` shows NO process name when the listener runs under another uid
(system daemons, containers). Do not trust "no owner = free".

```python
#!/usr/bin/env python3
import os, sys
def owners(port, proto='tcp'):
    hx = f'{port:04X}'
    fpath = f'/proc/net/{proto}'
    state = '0A' if proto == 'tcp' else '07'
    inodes = set()
    for line in open(fpath).read().splitlines()[1:]:
        p = line.split()
        if len(p) > 9 and p[3] == state and p[1].endswith(':' + hx):
            inodes.add(p[9])
    out = []
    for pid in os.listdir('/proc'):
        if not pid.isdigit():
            continue
        try:
            for fd in os.listdir(f'/proc/{pid}/fd'):
                ln = os.readlink(f'/proc/{pid}/fd/{fd}')
                if ln.startswith('socket:[') and ln[8:-1] in inodes:
                    uid = os.stat(f'/proc/{pid}').st_uid
                    cmd = open(f'/proc/{pid}/cmdline').read().replace('\0', ' ')[:60]
                    out.append((pid, uid, cmd))
        except (PermissionError, FileNotFoundError, ProcessLookupError):
            pass
    return out or ['HIDDEN (foreign uid)']
for port in [int(a) for a in sys.argv[1:]]:
    print(port, 'tcp:', owners(port), 'udp:', owners(port, 'udp'))
```

Hex gotcha: ports are hex in /proc/net/tcp — 9050 is `235A`, NOT `2342`
(an early misread cost half an hour of wrong conclusions).

## The canonical triple-tor layout found on the host

1. **System debian tor** (`tor@default`, user debian-tor): bare client,
   default SocksPort :9050, started earliest at boot → silently captured all
   local onion traffic. No hidden services configured (all commented). Fix:
   `sudo systemctl stop tor@default tor.service && sudo systemctl disable ...`.
2. **Docker zombie** (`ParanoidX-tor` container): tor inside container with no
   published ports — burns CPU, serves nothing. Fix: `docker stop` +
   `docker update --restart=no`.
3. **Native ParanoidX tor** (`paranoidx-tor-server.service`, torrc-server):
   THE legitimate one — holds the onion keys (hidden_services/), ControlPort
   :9051 (cookie auth), DNSPort :5353, and (after fix) SocksPort :9050.

## Verification recipe after repair

Cold onion circuits take 10–30 s to build; retry twice before declaring
failure. TLS test needs create_default_context on py3.14 (`ssl.wrap_socket`
is gone → AttributeError that looks like a service failure).

```python
import socket, ssl, socks, time
base = '/home/thomas/.local/share/ParanoidX/tor/hidden_services'
targets = [('smp', 5223), ('xftp', 443), ('dashboard', 80), ('auditor', 80)]
for name, port in targets:
    onion = open(f'{base}/{name}/hostname').read().strip()
    for attempt in range(3):
        try:
            s = socks.socksocket()
            s.set_proxy(socks.SOCKS5, '127.0.0.1', 9050, rdns=True)
            s.settimeout(30)
            t0 = time.time()
            s.connect((onion, port))
            note = ''
            if name == 'xftp':
                ctx = ssl.create_default_context()
                ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
                w = ctx.wrap_socket(s)
                note = f' {w.version()} {w.cipher()[0]}'
            print(f'OK {name}:{port} ({time.time()-t0:.0f}s){note}')
            break
        except Exception as e:
            if attempt == 2:
                print(f'FAIL {name}: {type(e).__name__} {e}')
            time.sleep(3)
```

Control-port sanity check (cookie auth):

```python
import socket, binascii
cookie = open('/home/thomas/.local/share/ParanoidX/tor/control_auth_cookie','rb').read()
s = socket.create_connection(('127.0.0.1', 9051), timeout=5)
f = s.makefile('rw')
f.write('AUTHENTICATE ' + binascii.hexlify(cookie).decode() + '\r\n'); f.flush()
print(f.readline())                       # 250 OK
f.write('GETINFO status/bootstrap-phase\r\n'); f.flush()
print(f.readline())                       # PROGRESS=100 TAG=done
f.write('GETINFO net/listeners/socks\r\n'); f.flush()
print(f.readline())                       # EMPTY means SocksPort not bound!
```

## Prevention proposals logged to KURILKA brainstorm (autotune)

- Port map single-source-of-truth yaml → renders torrc, systemd units, monitor.
- Node preflight: probe every expected port BEFORE starting; occupied by
  foreign process → die immediately with a named-owner error message.
- Monitor's onion test should ask OUR tor via control port which SOCKS it
  actually listens on, instead of blindly dialing fixed :9050.
- Preflight permission check: hidden_services dirs must be 700 or refuse start.
