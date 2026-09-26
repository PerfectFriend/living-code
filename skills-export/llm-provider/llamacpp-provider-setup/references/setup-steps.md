# Setup Steps for Local llama.cpp Provider

1. Start the server:
   ```bash
   llama-server -m /path/to/model.gguf -c 65536 -ngl 99 --host 0.0.0.0 --port 8080
   ```

2. Test the endpoint:
   ```bash
   curl -s -X POST http://localhost:8080/completion \
        -H "Content-Type: application/json" \
        -d '{"prompt":"Привет","n_predict":16}' | jq .
   ```

3. Configure Hermes:
   ```bash
   hermes config set providers.llamacpp.type llamacpp
   hermes config set providers.llamacpp.base_url http://localhost:8080
   hermes config set providers.llamacpp.model qwen2.5-7b-instruct-q4_k_m.gguf
   hermes config set model.default llamacpp
   ```

4. Test via Hermes:
   ```bash
   hermes -z "Расскажи короткий анекдот про программиста."
   ```