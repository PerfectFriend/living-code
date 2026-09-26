# Tor Hidden Services Patterns on PX Node (Critical Infrastructure)

Core rules for running multiple hidden services on the PX Node stack. Learned from a 2026-08-26och session where Tor was 'not fixed' for 3 hours due to config-validation loop.

## Rule 1: NEVER bind hidden service ports to host interface

**Anti-pattern (breaks stacking):**
```torrc
HiddenServicePort 443 127.0.0.1:5225   # XFTP
HiddenServicePort 443 127.0.0.1:80     # Dashboard (conflict, one kills other)
```

**Pattern (one service per port):**
```torrc
HiddenServicePort 5223 127.0.0.1:5223   # SMP
HiddenServicePort 443  127.0.0.1:5225   # XFTP (443 because XFTP default)
HiddenServicePort 80   127.0.0.1:18000  # Dashboard
HiddenServicePort 8000 127.0.0.1:8000   # ICE
HiddenServicePort 3478 127.0.0.1:3478   # TURN (coturn)
```

Port 443 of XFTP ≠ port 443 of dashboard, but never both on same target.

## Rule 2: Permissions on hidden_services dir (Do or Die)

**Every subdirectory of hidden_services MUST be 700**, never 775/750/etc.

```bash
mkdir -p ~/.local/share/ParanoidX/tor/hidden_services/turn
chmod 700 ~/.local/share/ParanoidX/tor/hidden_services/turn
# Verify
stat -c "%a %U" hidden_services/turn
# Expected: 700 <username>
```

**Fatal symptom**: Tor logs "Permissions too permissive" in syslog/journal, then `paranoidx-tor-server` enters auto-restart loop forever. No onion hostnames through SOCKS. Network shows TCP connect OK to Tor client, but nothing through SOCKS to hidden services. _You think Tor broken, it's not Tor._

## Rule 3: Onion keys are GOSподские (inviolable)

**Do not rotate** on schedule. **Do not regenerate** on "security improvement". **Do not accept** any tool that rotates keys without explicit user say-so.

Every rotation makes all existing client QR/addresses broken. Old onion configs / public channels (e.g. website) pereзагружаем services with no notification path.

## Rule 4: Tor SOCKS port and hidden services via chain

Hardware chain for torquemada:
```
PX Node (client): vpnchain (VPN1→VPN2 SOCKS→9050)
                  ↓
                 Tor daemon SOCKS @ :9050
                  ↓
        Hidden services advertised at :5223, :443, etc.
```

Tor's `Socks5Proxy 127.0.0.1:10815` (fail-closed) routes ALL Tor outbound through VPN chain. The hidden services sit **in** Tor, not proxied by it — they survive chain death.

**Critical**: if chain dies (any hop, xray configs stale, etc.), torSocks goes silent. User sees "can't connect". Verify with:
```bash
ss -tlnp | grep 10815                     # VPN chain SOCKS port alive?
curl -s --socks5-hostname 127.0.0.1:10815 https://api.ipify.org  # IP removes exit region?
```

## Rule 5: "Old binarאַ" — Build from canonical

**Forever lesson** (from 2026-08-25/26 night):

PX Node building from WRONG directory results in missing subsystems (silent pruning!). `/home/thomas/XAudit/PXNode` (a backup/fork) was missing `internal/vpnchain` and `internal/audit` which AT THE TIME was active and running in `/home/thomas/ParanoidX`. Deploying that binary kills the chain.

**Rule**: Before any `go build` or `go install -o /home/thomas/bin/ParanoidX`:
```bash
ls /home/thomas/XAudit/PXNode/internal/ | grep vpnchain     # Must exist!
ls /home/thomas/ParanoidX/internal/    | grep vpnchain     # Compare, don't trust
diff -r /home/thomas/XAudit/PXNode/internal /home/thomas/ParanoidX/internal | wc -l
```

If discrepancy: copy `cmd` + `internal` FROM live `/home/thomas/ParanoidX` to scratch (`/tmp/livebuild`), apply patches THERE, build FROM THERE. Never trust a canonical repo if it diverges.
