# User-specific llama.cpp setup notes

The user has a locally built llama.cpp server binary at:
  /home/thomas/llama-b10470/llama-server

GGUF models are stored in:
  /home/thomas/models/ollama_models/

Example command to start the server with a 16k context (suitable for deepseek-coder-v2:16b):
  /home/thomas/llama-b10470/llama-server -m /home/thomas/models/ollama_models/deepseek-coder-v2-16b.Q4_0.gguf -c 16384 -ngl 99 --host 0.0.0.0 --port 8080

Note: The user uses Ollama for some models, but for llama.cpp provider they convert models to GGUF and place them in the above directory.

When configuring the Hermes provider, set:
  hermes config set providers.llamacpp.model deepseek-coder-v2-16b.Q4_0.gguf
  (or whichever model filename)

See also: https://github.com/ggerganov/llama.cpp for server options.