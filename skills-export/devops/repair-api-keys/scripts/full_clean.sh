#!/bin/bash
# PERFECT CLEAN AND REPOPULATE FROM CANONICAL SOURCE

echo "=== FULL CLEAN ==="

# Remove ALL nvidia credentials except #1 (env)
for i in {100..2}; do
    hermes auth remove nvidia "$i" 2>/dev/null || true
done

# Remove ALL opencode-zen credentials
for i in {100..1}; do
    hermes auth remove opencode-zen "$i" 2>/dev/null || true
done

# Remove useless providers
hermes auth remove openai-api 1 2>/dev/null || true
hermes auth remove openai-api 1 2>/dev/null || true

echo "=== ADDING 21 CANONICAL KEYS ==="

# NVIDIA - 9 keys
nvidia_keys=(
    "nvapi-<REDACTED_в_экспорте>"
    "nvapi-<REDACTED_в_экспорте>"
    "nvapi-<REDACTED_в_экспорте>"
    "nvapi-<REDACTED_в_экспорте>"
    "nvapi-<REDACTED_в_экспорте>"
    "nvapi-<REDACTED_в_экспорте>"
    "nvapi-<REDACTED_в_экспорте>"
    "nvapi-<REDACTED_в_экспорте>"
    "nvapi-<REDACTED_в_экспорте>"
)

for key in "${nvidia_keys[@]}"; do
    hermes auth add nvidia --api-key "$key" 2>/dev/null && echo "✓ NVIDIA: ${key:0:16}..." || echo "✗ NVIDIA: ${key:0:16}..."
done

# OpenCode - 12 keys (NO duplicates)
opencode_keys=(
    "sk-<REDACTED_в_экспорте>"
    "sk-<REDACTED_в_экспорте>"
    "sk-<REDACTED_в_экспорте>"
    "sk-<REDACTED_в_экспорте>"
    "sk-<REDACTED_в_экспорте>"
    "sk-<REDACTED_в_экспорте>"
    "sk-<REDACTED_в_экспорте>"
    "sk-<REDACTED_в_экспорте>"
    "sk-<REDACTED_в_экспорте>"
    "sk-<REDACTED_в_экспорте>"
    "sk-<REDACTED_в_экспорте>"
    "sk-<REDACTED_в_экспорте>"
)

for key in "${opencode_keys[@]}"; do
    hermes auth add opencode-zen --api-key "$key" 2>/dev/null && echo "✓ OPENCODE: ${key:0:16}..." || echo "✗ OPENCODE: ${key:0:16}..."
done

echo "=== FINAL VERIFICATION ==="
hermes auth list | grep -E "(nvidia|opencode-zen)"