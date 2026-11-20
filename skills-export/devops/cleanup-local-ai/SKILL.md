---
name: cleanup-local-ai
version: 1.0.0
author: Thomas
license: MIT
metadata:
  hermes:
    tags: [cleanup, ai, disk-space, ml]
    related_skills: [using-superpowers]
description: Clean AI models, ollama, lemonade, llama.cpp builds.

---

## When to Use
- User requests to free disk space by removing local AI/ML runtime artifacts
- Need to clean up models, ollama, lemonade, llama.cpp builds and their caches
- User explicitly says 'delete all models AI потому что они всё равно не работают'
- User says 'remove ollama, lemonade, llama.cpp и всё остальное что запускает локальные нейросети'

---

## Always-on rules
- AI model directories under ~/models/, ~/.ollama/, ~/.local/lemonade/, ~/lemonade-extra/, ~/build/llama.cpp* are candidate for removal when user requests disk cleanup
- Always use `sudo rm -rf` when directories are root-owned (common with build artifacts and llama.cpp)
- HuggingFace cache at ~/.cache/huggingface/ accumulates model weights and should be cleared when removing local models
- Whisper.cpp model binaries (for-tests-ggml-*.bin, ggml-*.bin) should be removed per-user request
- Preserve LivingCode/ and ComfyUI/ project-specific models unless explicitly requested otherwise

---

## Procedure (in order)

### 1. Identify AI model directories
Check these common locations for AI/ML artifacts:
- `du -sh /home/thomas/models/` — main model repo (encoders, whisper, TTS)
- `du -sh /home/thomas/.ollama/` — Ollama runtime and GGUF models
- `du -sh /home/thomas/.local/lemonade/` — Lemonade application
- `du -sh /home/thomas/lemonade-extra/` — extra model files (typically .gguf)
- `du -sh /home/thomas/build/llama.cpp*` — llama.cpp builds (vk, fresh variants)
- `du -sh /home/thomas/.cache/huggingface/` — HuggingFace model hub cache
- `du -sh /home/thomas/whisper.cpp/` — Whisper model binaries

### 2. Remove AI model files
- Delete `rm -rf /home/thomas/models/` (contains encoders/, whisper/ etc.)
- Delete model .gguf files: `rm -rf /home/thomas/lemonade-extra/`
- Remove Whisper model binaries: `rm -f /home/thomas/whisper.cpp/for-tests-ggml-*.bin /home/thomas/whisper.cpp/ggml-*.bin`

### 3. Remove runtimes
- Delete Ollama: `rm -rf /home/thomas/.ollama/`
- Delete Lemonade: `rm -rf /home/thomas/.local/lemonade/`

### 4. Remove llama.cpp builds
- Delete llama.cpp build directories: `rm -rf /home/thomas/build/llama.cpp/` and `rm -rf /home/thomas/build/llama.cpp-fresh/`

### 5. Clean HuggingFace cache
- Delete cache: `rm -rf /home/thomas/.cache/huggingface/`

### 6. Handle permissions
- If `rm -rf` fails with "Permission denied", the directory is likely root-owned
- Use `sudo rm -rf <path>` to escalate
- Example: `sudo rm -rf /home/thomas/models/` and `sudo rm -rf /home/thomas/lemonade-extra/`

---

## Verification
After cleanup, verify disk space:
```bash
du -sh /home/thomas/models/ 2>/dev/null || echo "models: removed"
du -sh /home/thomas/.ollama/ 2>/dev/null || echo "ollama: removed"
du -sh /home/thomas/.local/lemonade/ 2>/dev/null || echo "lemonade: removed"
du -sh /home/thomas/lemonade-extra/ 2>/dev/null || echo "lemonade-extra: removed"
du -sh /home/thomas/build/llama.cpp/ 2>/dev/null || echo "llama.cpp build: removed"
du -sh /home/thomas/build/llama.cpp-fresh/ 2>/dev/null || echo "llama.cpp-fresh: removed"
du -sh /home/thomas/.cache/huggingface/ 2>/dev/null || echo "huggingface cache: removed"
```

## Pitfalls
- **Permission denied on rm -rf**: Directories may be root-owned (build artifacts, llama.cpp). Always have `sudo` ready.
- **HuggingFace cache growth**: ~/.cache/huggingface/ grows by ~13G per model set. Clear in tandem with model removal.
- **Whisper.cpp binaries**: Model .bin files in whisper.cpp/ are often forgotten. Check explicitly.
- **Don't remove LivingCode/ or ComfyUI project models** unless user specifies — those are project-specific, not runtime artifacts.
- **llama.cpp-fresh** is a separate build directory from llama.cpp; both should be checked and removed if requested.
