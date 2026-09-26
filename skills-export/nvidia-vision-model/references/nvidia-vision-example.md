# Example: Describe an image using NVIDIA nemotron-3-nano-omni-30b-a3b-reasoning via Hermes

## Via curl (using the NVIDIA API directly)

```bash
API_KEY="your_nvidia_api_key_here"
IMAGE_PATH="/path/to/image.png"

BASE64_IMAGE=$(base64 -w 0 "$IMAGE_PATH")

curl -s https://integrate.api.nvidia.com/v1/chat/completions \
  -H "Authorization: Bearer $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "nemotron-3-nano-omni-30b-a3b-reasoning",
    "messages": [
      {
        "role": "user",
        "content": [
          {"type": "text", "text": "Describe what you see in this image."},
          {"type": "image_url", "image_url": {"url": "data:image/png;base6f,'"$BASE64_IMAGE"'"}}
        ]
      }
    ],
    "max_tokens": 512,
    "temperature": 0.2
  }' | jq .
```

## Expected output (truncated for brevity)

```json
{
  "id": "chatcmpl-cc72fcf1-7e7d-4b4f-bba2-97fe54dd2453",
  "object": "chat.completion",
  "created": 1787194588,
  "model": "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "This image displays a vertical, futuristic digital menu interface set against a dark background with glowing blue and purple neon lines and particle effects, resembling a cybersecurity dashboard or a sci-fi game menu.\n\nAt the very top, the title \"ОХРАНА\" (Russian for \"Security\") is written in white capital letters.\n\nBelow the title is a list of seven menu options, each featuring a glowing icon on the left and corresponding Russian text on the right:\n\n1.  **Проекты** (Projects) - Next to an icon of a building or structure.\n2.  **Камеры** (Cameras) - Next to an icon resembling a camera lens or eye.\n3.  **Датчики** (Detectors) - Next to an icon showing signal bars or waves.\n4.  **Исполнители** (Executors/Implementers) - Next to a complex, gear-like icon.\n5.  **Тревоги** (Alarms) - Next to an icon of a cloud.\n6.  **Уведомления** (Notifications) - Next to a gear or mechanical icon.\n7.  **Система** (System) - Next to an icon resembling a network node or system diagram.",
        "reasoning_content": "..."
      },
      "finish_reason": "stop"
    }
  ],
  "usage": {
    "prompt_tokens": 314,
    "completion_tokens": 1434,
    "total_tokens": 1748
  }
}
```

## Via Hermes CLI (one-shot)

```bash
hermes -z "Describe this image." \
       --model nemotron-3-nano-omni-30b-a3b-reasoning \
       --provider nvidia \
       --attach /path/to/image.png
```

## Via execute_code (Python) – see skill body for full example.