# GUI Monitor Tray Fix — system python3 vs venv python3

## Problem
`node-monitor.py` (GTK3 + AyatanaAppIndicator3) failed to import `gi` module when run from Hermes venv:
```
ModuleNotFoundError: No module named 'gi'
```
The venv Python3 (`/home/thomas/.hermes/hermes-agent/venv/bin/python3`) lacks PyGObject bindings, while the system Python3 (`/usr/bin/python3`) has them installed.

## Fix
Change the shebang from `#!/usr/bin/env python3` to `#!/usr/bin/env /usr/bin/python3`:
```bash
sed -i '1s|.*|#!/usr/bin/env /usr/bin/python3|' /home/thomas/ParanoidX/node-monitor.py
chmod +x /home/thomas/ParanoidX/node-monitor.py
```

Or more generally, always use system Python3 for GTK/Ayatana apps, never the Hermes venv Python3.

## Verification
```bash
# After fix, run with system python3
/usr/bin/python3 /home/thomas/ParanoidX/node-monitor.py
# Should start and create AppIndicator3 in system tray
```

## Related
- Skill: `px-node-operations` (devops/px-node-operations)
- Reference: `references/xray-config-updater.md`
- Monitor log: `~/.local/share/ParanoidX/headless-monitor.log`