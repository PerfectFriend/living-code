#!/bin/bash
# Template for Living Code agent wrappers
# Customize PROMPT, NEXT_JOB_ID, MODEL, PROVIDER for each agent

# Get arguments or use defaults
PROMPT="${1:-''}"
NEXT_JOB_ID="${2:-''}"
MODEL="${3:-''}"
PROVIDER="${4:-''}"

# Fallback chain (ordered by preference)
FALLBACK_CHAIN=(
    "nvidia/nemotron-3-super-120b-a3b|nvidia"
    "nvidia/nemotron-3-ultra-550b-a55b|nvidia"
    "qwen2.5-coder:7b|ollama"
    "deepseek-coder-v2:16b|ollama"
    "DeepSeek-Qwen3-8B-GGUF|lemonade"
)

# If specific model/provider provided, use them first
if [ -n "$MODEL" ] && [ -n "$PROVIDER" ]; then
    FALLBACK_CHAIN=("$MODEL|$PROVIDER" "${FALLBACK_CHAIN[@]}")
fi

# Try each model/provider in the chain
for pair in "${FALLBACK_CHAIN[@]}"; do
    IFS='|' read -r m p <<< "$pair"
    echo "Trying model=$m, provider=$p"
    
    # Run hermes agent with the prompt
    OUTPUT=$(hermes chat -z "$PROMPT" -m "$m" --provider "$p" 2>&1)
    EXIT_CODE=$?
    
    if [ $EXIT_CODE -eq 0 ]; then
        echo "Success with model=$m, provider=$p"
        echo "$OUTPUT"
        
        # If there's a next job ID, trigger it
        if [ -n "$NEXT_JOB_ID" ]; then
            echo "Triggering next job: $NEXT_JOB_ID"
            hermes cron run "$NEXT_JOB_ID"
        fi
        exit 0
    else
        echo "Failed: $OUTPUT"
    fi
done

echo "All fallback attempts failed"
exit 1