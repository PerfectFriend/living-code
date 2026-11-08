# Host model map — on-disk AI model files (verify sizes live before quoting)

## LLM GGUF
- ~/models/uncensored-9b/DeepSeek-V4-Pro-Qwen3.5-9B-UNCENSORED-heretic.i1-Q4_K_M.gguf — 5.6 GB
- ~/.hermes/models/ — same file, duplicate — 5.6 GB
- ~/lemonade-extra/qwen3.5-9B-super-coder-Q4_0.gguf — 5.5 GB + qwen3.5-9B-super-coder-mmproj.gguf — 0.9 GB
- /var/snap/lemonade-server/common/.cache/huggingface/hub/models--local--qwen3.5-9B-super-coder/ — same pair (snap copy)
- ~/LivingCode/models/mimo-gguf/MiMo-V2.6-Distill-Qwen-9B-Q4_K_M.gguf — 5.8 GB
- ~/LivingCode/models/clef/Cloudflare_clef-flash-Q4_K_M.gguf — 5.8 GB
- ~/.cache/huggingface/hub/models--unsloth--Llama-3.2-1B-Instruct-GGUF/.../Llama-3.2-1B-Instruct-UD-Q4_K_XL.gguf — ~0.8 GB
- /var/snap/lemonade-server/.../models--unsloth--Qwen3-0.6B-GGUF/.../Qwen3-0.6B-Q4_0.gguf — 0.4 GB
- ~/.cache/huggingface/hub/models--nomic-ai--nomic-embed-text-v1-GGUF/.../nomic-embed-text-v1.Q4_K_S.gguf — 75 MB (embeddings)
- HF repo mradermacher/DeepSeek-...-UNCENSORED-heretic-GGUF — 4.6 GB total, main blob is *.downloadInProgress (partial download)
- ollama: ~/.ollama/models/blobs/sha256-74a4... — 468 MB, one registered model (name via manifests)

## Diffusion (image pipeline only, not llama-server)
- ~/models/sd/flux1-schnell-Q4_K_S.gguf — 6.8 GB
- ~/models/sd/sd15-v1-5-pruned-emaonly.safetensors — 4.3 GB; sd-turbo.safetensors — 4.5 GB; sd_turbo.safetensors — 4.1 GB
- /var/snap/lemonade-server/.../sd_xl_turbo_1.0_fp16.safetensors — 6.9 GB
- ~/models/encoders/t5xxl_fp8_e4m3fn.safetensors — 4.9 GB; clip_l.safetensors — 246 MB
- ~/ComfyUI/models/vae/ae.safetensors — 335 MB

## STT
- ~/models/whisper/ggml-small.bin — 488 MB; ggml-base.bin — 148 MB (whisper.cpp format)
- HF Systran/faster-whisper: base 142 MB, small 464 MB, medium 1.5 GB

## TTS
- ~/.local/share/tts/tts_models--multilingual--multi-dataset--xtts_v2 — 1.8 GB (model.pth)
- ~/.w420/tts-server/models/VibeVoice-Realtime-0.5B/model.safetensors — 2.0 GB
- ~/.hermes/profiles/cathedral/cache/piper-voices/ru_RU-denis-medium.onnx — Piper voice
- ~/LivingCode/models/laya-multilingual/model.safetensors — 644 MB; laya-onnx/ — 1.3 GB

## Small / embeddings / config-only HF entries
- all-MiniLM-L6-v2 — 42 MB (blob .incomplete = partial); Qwen2.5-0.5B, Qwen2.5-0.5B-Instruct, Qwen3.5-2B-Base, musicgen-small, encodec, strands-decider-2B — config-only

## Not scanned / empty
- /mnt/F2DB-14E5 (USB): no model files >20 MB
- /var/lib/lemonade, /root: unreadable without sudo
