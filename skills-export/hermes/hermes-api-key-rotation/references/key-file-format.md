# LLM-API-KEYS.md File Format

The source file for API keys (`LLM-API-KEYS.md`) follows a specific format that the monitoring script parses.

## Format Rules

1. **Section Headers**: Indicate the provider
   - Lines containing "nvidia" and "api" and "key" → NVIDIA provider
   - Lines containing "opencode" and "api" and "key" → OpenCode Zen provider
   - Lines containing "groq" → Groq API provider
   - Lines containing "google" and "ai" and "studio" → Google AI Studio provider

2. **Key Lines**: After a section header, subsequent non-empty, non-comment lines are checked for key patterns
   - Valid key patterns:
     - `nvapi-...` → NVIDIA key
     - `sk-...` → OpenCode Zen key
     - `gsk_...` → Groq API key
     - `AQ....` → Google AI Studio key
   - Keys are typically the first word/token on the line
   - Lines that don't match these patterns are ignored

3. **Ignored Content**:
   - Empty lines
   - Lines starting with `#` (comments)
   - Lines containing redacted placeholders (e.g., `«redacted:...»`)
   - Lines containing disallowed characters in keys (only alphanumeric, `.`, `_`, `-` allowed)

## Example File Structure

```
# NVIDIA API Keys
nvapi-<REDACTED_в_экспорте>
nvapi-<REDACTED_в_экспорте>
nvapi-<REDACTED_в_экспорте>
nvapi-<REDACTED_в_экспорте>
nvapi-<REDACTED_в_экспорте>
nvapi-<REDACTED_в_экспорте>
nvapi-<REDACTED_в_экспорте>
nvapi-<REDACTED_в_экспорте>
nvapi-<REDACTED_в_экспорте>

# OpenCode Zen API Keys
«redacted:sk-...»
«redacted:sk-...»
# (actual keys would be here in real file)

# Groq API Key
gsk_...  # Example pattern

# Google AI Studio
AQ.Ab8RN6IyyHY1LSXuY2SsyZwmXV5IRSVaAaSEJ0W5zpVUKEA_ow  # Example pattern
```

## Notes
- The monitoring script ignores lines that look like comments or contain the word "redacted"
- Keys are extracted as the first token/word on each qualifying line
- Provider detection happens before key extraction; the last seen section header determines the provider for subsequent key lines