---
name: repair-api-keys
description: Reset Hermes auth to canonical 21 keys from LLM-API-KEYS.md
category: devops
---

# Repair Hermes API Keys

**Purpose**: Completely clean Hermes auth config and repopulate with ONLY the canonical keys from `/home/thomas/Documents/ObsidianVault/LLM-API-KEYS.md`.

**Canonical source**: `/home/thomas/Documents/ObsidianVault/LLM-API-KEYS.md` — contains exactly:
- **9 NVIDIA keys** (nvapi-*)
- **12 OpenCode keys** (sk-*, no duplicates)

## Usage

```bash
/home/thomas/full_clean.sh
```

Or run the skill steps manually:

1. **Full clean** — remove ALL credentials except NVIDIA_API_KEY env:
   ```bash
   # Remove all NVIDIA except #1
   for i in {100..2}; do hermes auth remove nvidia "$i" 2>/dev/null || true; done
   
   # Remove all OpenCode
   for i in {100..1}; do hermes auth remove opencode-zen "$i" 2>/dev/null || true; done
   
   # Remove useless providers
   hermes auth remove openai-api 1 2>/dev/null || true
   hermes auth remove openai-api 1 2>/dev/null || true
   ```

2. **Add canonical keys** — exactly 21 keys:
   ```bash
   # NVIDIA (9)
   nvidia_keys=( "nvapi-<REDACTED_в_экспорте>" ... )
   for key in "${nvidia_keys[@]}"; do hermes auth add nvidia --api-key "$key"; done
   
   # OpenCode (12)
   opencode_keys=( "sk-<REDACTED_в_экспорте>" ... )
   for key in "${opencode_keys[@]}"; do hermes auth add opencode-zen --api-key "$key"; done
   ```

3. **Verify**:
   ```bash
   hermes auth list | grep -E "(nvidia|opencode-zen)"
   # Should show: nvidia (10), opencode-zen (12)
   ```

## Script Location

`/home/thomas/full_clean.sh` — executable, ready to run.

## When to Use

- After Hermes auth gets polluted with duplicates/fake keys
- After rotating keys in LLM-API-KEYS.md
- Before testing key rotation (ensures clean baseline)
- Any time auth config needs hard reset to canonical state

## Cron Integration

The `monitor_llm_keys.sh` cron job (every 30 min) handles **rotation only** (reset exhaustion). It should NOT add keys — only this script adds canonical keys.