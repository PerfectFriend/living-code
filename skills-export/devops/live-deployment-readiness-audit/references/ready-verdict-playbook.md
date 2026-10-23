# Ready-Verdict Playbook

Worked sequence and the signal/benign-twin table. Adapt names to the deployment.

## Probe Sequence

```bash
# 1. Service identity and start time
systemctl is-active <unit>
systemctl show -p ExecStart --value <unit>
systemctl show -p ActiveEnterTimestamp --value <unit>

# 2. Log recency vs start time
ls -l --time-style=full-iso <logdir>/*.log

# 3. Measured growth (never size/age)
s1=$(stat -c %s <logdir>/main.log); sleep 60
s2=$(stat -c %s <logdir>/main.log); echo "$((s2-s1)) bytes/min"

# 4. Noise attribution
grep -aoE '\[[A-Za-z_.]+\]' <logdir>/main.log | sort | uniq -c | sort -rn | head

# 5. Host addressing
ip -4 addr | grep 'inet '

# 6. Device reachability, only once subnets agree
ping -c 2 <device_ip>; nc -z <device_ip> <port>
```

## Benign Twins

The signal that triggered the question, and what actually distinguishes it from a
real fault.

| Signal | Benign twin | Distinguish by |
|-------|-------------|----------------|
| ImportError on a smoke test | Test ran under the wrong interpreter | Compare venv path to `ExecStart`; check the service's own startup log |
| Startup-failed traceback in a log | Log predates current start | Log mtime vs `ActiveEnterTimestamp` |
| Enormous log growth | Extrapolated from file age, not measured | Measure bytes over a real window |
| All devices offline | Host is on a foreign subnet | `ip -4 addr` vs device subnet |
| One interface has no IPv4 | Traffic rides another interface | Address in the right subnet, anywhere |
| Rediscovery returns nothing | ARP cache empty; nothing addressed it yet | `ip neigh show`; one `ping` seeds it |
| Model "not installed" | Different interpreter than the service | Service startup logged the model loading |
| Device row has no MAC | Rediscovery structurally impossible | Config gap, not a transient fault |
| Endpoint returns generic error | Handler is a placeholder, not the monitor | Trace the call into the real service |

## Reporting Rules

- One MAC-like string in a database does not attribute a device. Say attribution
  is unconfirmed until the record is traced.
- Verified-here and requires-stand sections are both mandatory, even if one is a
  single line.
- Name the unproven end-to-end sequence explicitly, in order, so the user can run
  it and know what a pass looks like.
- When the user defuses a concern ("the network will come back"), drop it
  permanently from the findings and convert it into the one check that must pass
  afterwards. Do not re-raise it.

## Verdict Template

```
VERDICT: ready for physical testing / not ready — <one clause>

Verified here:
- <component>: <evidence>
- <component>: <evidence>

Requires the stand (unproven):
1. <step> — pass looks like <observable>
2. <step> — pass looks like <observable>

When <condition> returns, check: <single command>
```