# Using NVIDIA Nemotron Vision Model for UI Mockup Description

The `nemotron-3-nano-omni-30b-a3b-reasoning` model from NVIDIA can accept image inputs and generate detailed descriptions. This is useful for turning a UI mockup (sketch, screenshot, or design) into actionable implementation steps.

## How to Use via Hermes

1. Ensure the NVIDIA API key is set in `~/.hermes/.env`:
   ```
   NVIDIA_API_KEY=your_actual_key_here
   ```

2. Verify the model is available in Hermes config:
   ```bash
   hermes config show providers.nvidia.models
   ```
   You should see `nemotron-3-nano-omni-30b-a3b-reasoning` listed.

3. Run a one-shot command to describe an image:
   ```bash
   hermes -z "Describe what you see in this image." --model nemotron-3-nano-omni-30b-a3b-reasoning --provider nvidia
   ```
   Then drag and drop the image into the chat, or provide the image path if the model can access the filesystem (note: the vision input requires base64 encoding; the one-shot method may not support direct file input—use the `execute_code` skill with a script that reads the image, encodes it, and sends it via the NVIDIA API).

## Example Python Snippet (for execute_code)

```python
import base64, requests, os
api_key = os.environ.get('NVIDIA_API_KEY')
url = 'https://integrate.api.nvidia.com/v1/chat/completions'
headers = {
    'Authorization': f'Bearer {api_key}',
    'Content-Type': 'application/json'
}
def encode_image(path):
    with open(path, 'rb') as f:
        return base64.b64encode(f.read()).decode('utf-8')
image_path = '/path/to/mockup.png'
b64 = encode_image(image_path)
payload = {
    "model": "nemotron-3-nano-omni-30b-a3b-reasoning",
    "messages": [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": "Describe the UI elements, layout, and any text visible."},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}}
            ]
        }
    ],
    "max_tokens": 512,
    "temperature": 0.2
}
resp = requests.post(url, headers=headers, json=payload)
print(resp.json()['choices'][0]['message']['content'])
```

## Notes
- The model excels at identifying icons, text, layout structure, and color themes.
- Use the description to derive component hierarchies, navigation routes, and styling hints.
- For best results, crop the image to the relevant UI portion and ensure good lighting/contrast.