---
name: cron-scripts-linux-migration
description: "Migrate cron scripts Windows→Linux via paths.yaml resolver."
version: 1.0
author: Hermes Agent
license: MIT
platforms: [linux]
tags: [cron, linux-migration, paths, godmode, living-code]
---

# Cron Scripts Linux Migration

**Problem:** 25+ cron scripts in `/home/thomas/.hermes/scripts/` and wrappers in `/home/thomas/.hermes/scripts/wrappers/` contained hardcoded Windows paths (`C:/LivingCode`, `C:/Vault`, `C:/Users/tomas/...`, `AppData`).

**Solution:** Unified path configuration via `/home/thomas/the-grimoire/ru/configs/paths.yaml` + Python resolver module `/home/thomas/the-grimoire/ru/scripts/paths.py`.

## Path Configuration

### `paths.yaml` — Single Source of Truth
```yaml
paths:
  home: "/home/thomas"
  vault: "/home/thomas/Documents/ObsidianVault"
  grimoire: "/home/thomas/the-grimoire"
  hermes_profiles: "/home/thomas/.hermes"
  hermes_scripts: "/home/thomas/.hermes/scripts"

derived:
  grimoire_scripts: "{grimoire}/ru/scripts"
  grimoire_configs: "{grimoire}/ru/configs"
  vault_evolution: "{vault}/Evolution"
  vault_archive: "{vault}/archive"
  hermes_venv_python: "{hermes_profiles}/hermes-agent/venv/bin/python"
```

### `paths.py` — Resolver Module
```python
import yaml
from pathlib import Path

_CONFIG = None

def _load():
    global _CONFIG
    if _CONFIG is None:
        with open("/home/thomas/the-grimoire/ru/configs/paths.yaml") as f:
            _CONFIG = yaml.safe_load(f)
    return _CONFIG

def _resolve(path: str) -> Path:
    cfg = _load()
    for key, val in cfg["paths"].items():
        path = path.replace(f"{{{key}}}", val)
    for key, val in cfg["derived"].items():
        path = path.replace(f"{{{key}}}", val)
    return Path(path).expanduser().resolve()

def get_vault() -> Path: return _resolve("{vault}")
def get_grimoire() -> Path: return _resolve("{grimoire}")
def get_grimoire_scripts() -> Path: return _resolve("{grimoire_scripts}")
def get_grimoire_configs() -> Path: return _resolve("{grimoire_configs}")
def get_hermes_profiles() -> Path: return _resolve("{hermes_profiles}")
def get_hermes_scripts() -> Path: return _resolve("{hermes_scripts}")
def get_hermes_python() -> Path: return _resolve("{hermes_venv_python}")
```

## Script Migration Table

| Script | Old Windows Paths | New Resolver Calls |
|--------|-------------------|-------------------|
| `textbook_learn.py` | `C:/Vault` | `get_vault()` |
| `model_registry_health.py` | `C:/Users/tomas/...`, `C:/LivingCode` | `get_grimoire_scripts()`, `get_hermes_python()` |
| `vault_git_sync.py` | `C:/Vault`, `C:/LivingCode`, `C:/Users/tomas/the-grimoire` | `get_vault()`, `get_grimoire()` |
| `pulse_watchdog.py` | `C:/Users/tomas/...`, `C:/Vault`, Win python | `get_grimoire_scripts()`, `get_vault()`, `get_hermes_python()` |
| `extinction.py` | `C:/Users/tomas/...`, `C:/Vault` | `get_grimoire_scripts()`, `get_vault()`, `get_grimoire_configs()` |
| `cycle_start.py` | `C:/LivingCode`, `C:/Vault`, `C:/Users/tomas/...` | `get_vault()`, `get_grimoire()`, `get_grimoire_scripts()`, `get_hermes_python()` |
| `encrypted_comm.py` | `C:/LivingCode` | `get_vault()` |
| `encrypted_comm_cron.py` | `C:/LivingCode/scripts` | `/home/thomas/GodModeCoder/scripts` |
| `banner_deploy.py` | `C:/LivingCode` | `/home/thomas/GodModeCoder`, `get_grimoire_scripts()` |
| `banner_deploy_poller.py` | `C:/LivingCode` | `get_grimoire_scripts()` |
| `banner_deploy_poller_wrapper.py` | `C:/LivingCode/...` | `/home/thomas/GodModeCoder/...` |
| `dj_studio.py` | `C:/LivingCode`, `C:/LivingCode/totomoto_audio` | `/home/thomas/GodModeCoder`, `/home/thomas/GodModeCoder/totomoto_audio` |
| `dj_studio_poller.py` | `C:/LivingCode` | `/home/thomas/GodModeCoder`, `get_grimoire_scripts()` |
| `filter_overlord.py` | `C:/LivingCode`, `C:/Vault` | `/home/thomas/GodModeCoder`, `self.vault_root` |
| `filter_overlord_cron.py` | `C:/LivingCode/scripts` | `/home/thomas/GodModeCoder/scripts` |
| `evolution_engine.py` | `C:/LivingCode/Projects/...` | `/home/thomas/GodModeCoder/Projects/...` |
| `evolution_*_cron.py` (5) | `C:/LivingCode/scripts`, `/home/thomas/LivingCode/scripts` | `/home/thomas/GodModeCoder/scripts` |
| `professor_sync.py` | `C:/LivingCode`, `C:/Vault` | `get_grimoire_scripts()`, `get_vault()` |
| `professor_sync_cron.py` | `C:/LivingCode/scripts` | `/home/thomas/GodModeCoder/scripts` |
| `holy_code_deploy.py` | `C:/LivingCode/...` | `/home/thomas/GodModeCoder/...` |
| `holy_code_deploy_poller.py` | `C:/LivingCode/...` | `/home/thomas/GodModeCoder/...` |
| `model_registry.py` | `C:/LivingCode` | `/home/thomas/GodModeCoder` |
| `cycle_start_cron.py` | `C:/LivingCode/scripts` | `/home/thomas/GodModeCoder/scripts` |
| `professor_sync_cron.py` | `C:/LivingCode/scripts` | `/home/thomas/GodModeCoder/scripts` |

## Wrapper Scripts (in `/home/thomas/.hermes/scripts/wrappers/`)

All updated to use `/home/thomas/GodModeCoder/scripts` as working directory.

## Usage Pattern in Scripts

```python
import sys
sys.path.insert(0, "/home/thomas/the-grimoire/ru/scripts")
from paths import get_vault, get_grimoire, get_grimoire_scripts, get_grimoire_configs, get_hermes_python, get_hermes_scripts

VAULT = get_vault()
SCRIPTS = get_grimoire_scripts()
PYTHON = get_hermes_python()
# Use VAULT / "Evolution", SCRIPTS / "script.py", etc.
```

## Verification

```bash
# Zero Windows paths should remain
grep -r "C:\\\\|C:/Users|C:/Vault|C:/LivingCode|AppData" /home/thomas/.hermes/scripts/
# Expected: 0 matches
```

## Key Files Modified

- `/home/thomas/the-grimoire/ru/configs/paths.yaml` — config
- `/home/thomas/the-grimoire/ru/scripts/paths.py` — resolver
- 25+ scripts in `/home/thomas/.hermes/scripts/`
- 15+ wrappers in `/home/thomas/.hermes/scripts/wrappers/`

## Migration Principle

> **Only edit `paths.yaml` when migrating to a new system. Never hardcode paths in scripts.**