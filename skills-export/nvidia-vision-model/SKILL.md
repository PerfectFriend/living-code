---
name: nvidia-vision-model
description: Use NVIDIA vision model to describe images in Hermes.
---

Use NVIDIA's `nemotron-3-nano-omni-30b-a3b-reasoning` model for image understanding and visual question answering within Hermes workflows. This model accepts image inputs (base64-encoded) and returns detailed descriptions.

## When to Use
- You need to describe screenshots, diagrams, or photos.
- You want to extract text or metadata from images via a vision-language model.
- You are working with Hermes and have access to the NVIDIA API credentials.

## Setup
1. Ensure your NVIDIA API key is present in `~/.hermes/.env`:
   ```bash
   NVIDIA_API_KEY=your_actual_key_here
   ```
2. Add the model to your Hermes configuration (run once):
   ```bash
   hermes config set providers.nvidia.models.nemotron-3-nano-omni-30b-a3b-reasoning.context_length 128000
   hermes config set providers.nvidia.models.nemotron-3-nano-omni-30b-a3b-reasoning.thinking true
   ```
   (These keys are stored under `providers.nvidia.models.*`.)

## Usage
### Via Hermes CLI (one-shot)
```bash
hermes -z "Describe this image." \
       --model nemotron-3-nano-omni-30b-a3b-reasoning \
       --provider nvidia \
       --attach /path/to/image.png
```
> The `--attach` flag automatically encodes the image and sends it as part of the message.

### Via execute_code (Python)
```python
import os, base64, json, requests

# Load API key from .env (already exported in Hermes env)
api_key = os.environ.get('NVIDIA_API_KEY')
if not api_key:
    raise RuntimeError('NVIDIA_API_KEY not set')

url = 'https://integrate.api.nvidia.com/v1/chat/completions'
headers = {
    'Authorization': f'Bearer {api_key}',
    'Content-Type': 'application/json'
}

def encode_image(path):
    with open(path, 'rb') as f:
        return base64.b64encode(f.read()).decode('utf-8')

image_b64 = encode_image('/path/to/image.png')
payload = {
    "model": "nemotron-3-nano-omni-30b-a3b-reasoning",
    "messages": [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": "Describe what you see in this image."},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{image_b64}"}}
            ]
        }
    ],
    "max_tokens": 512,
    "temperature": 0.2
}

resp = requests.post(url, headers=headers, json=payload, timeout=30)
resp.raise_for_status()
print(resp.json()['choices'][0]['message']['content'])
```

## Pitfalls & Troubleshooting
- **404 errors**: Ensure you are using the correct base URL `https://integrate.api.nvidia.com/v1` and the exact model ID as listed in `hermes config show` output.
- **Missing API key**: The key must be in `~/.hermes/.env` as `NVIDIA_API_KEY=` or exported in the environment.
- **Model not found**: Run `hermes config show providers.nvidia.models` to verify the model entry exists; if not, add it with the `hermes config set` commands above.
- **Token limits**: The model supports up to 128k context; keep image size reasonable (under ~5MB) to avoid request overhead.
- **Response truncation**: Increase `max_tokens` if the description is cut off.

## References
- See `references/nvidia-vision-example.md` for a sample curl command and expected output.