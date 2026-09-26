# Ollama Model Configuration for Hermes

## Key Issue: Runtime Context is Model-Baked

Ollama bakes `num_ctx` into the model manifest at creation time. Hermes config `context_length` does NOT override it.

### Symptoms
- `ollama list` shows model present
- `curl localhost:11434/api/tags` shows `"context_length": 32768` (default)
- Hermes config says `context_length: 131072` or `65536`
- Model fails or truncates at 32K tokens

### Fix: Create Custom Model with Modelfile

```bash
cat > /tmp/Modelfile << 'EOF'
FROM qwen2.5-coder:7b
PARAMETER num_ctx 65536
PARAMETER num_predict 32768
EOF
ollama create qwen2.5-coder:7b-64k -f /tmp/Modelfile
```

### Verify

```bash
curl -s http://localhost:11434/api/tags | jq '.models[] | {name, context_length: .details.context_length}'
# Should show 65536
```

### Update Hermes Config

```yaml
model:
  provider: ollamacustom
  base_url: http://localhost:11434/v1
  default: qwen2.5-coder:7b-64k
providers:
  ollamacustom:
    name: Ollama
    base_url: http://localhost:11434/v1
    model: qwen2.5-coder:7b-64k
    discover_models: true
    models:
      qwen2.5-coder:7b-64k:
        context_length: 65536
    context_length: 65536
```

### Important Notes

- Must **restart/reload Hermes** after config change
- `ollama pull` does NOT allow setting `num_ctx` — must use Modelfile
- Original model unchanged; custom model is lightweight layer (shares blobs)
- `num_predict` limits max output tokens; set to ~50% of `num_ctx` for safety
- Minimal reliable context for Hermes tool use: **65536**