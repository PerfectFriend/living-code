---
name: local-llm-user-setup
description: Local LLM setup for Hermess with user prefs.
version: 1.0.0
tags: [local-llm, hermess, opencode]
license: MIT
---
local-llm-user-setup: Use when setting up local llama.cpp models for Hermess workflow, managing OpenCode Zen free-model lifecycle, or configuring port mappings between Hermes and local model servers. Embeds user's Russian informal style ("братик"), concise direct answers, zero fluff. Never use Nemotron Ultra 550 for code. Free OpenCode models expire — local GGUF is the only guaranteed-independent approach. Port mismatch (8080 vs 8081) is the #1 rookie error — verify llama-server port matches config.yaml llamacpp.base_url.

## User Preference Embedding

Captured from session with user "Master Inquisitor" — 26 August 2026.
Tone: Russian informal ("братик"), high autonomy, concise direct answers, zero fluff. Dislikes: fake "RC" marks, verbose explanations when direct answer suffices, formatting overhead that obscures meaning. Communication rule: every response should feel warm and adorable but get to the point. No markerouette, no "as an AI language model", no boilerplate disclaimers unless explicitly requested. Credential handling: Any API keys, tokens, passwords must be [REDACTED]. No live trading or live market connections will be enabled (dry_run: true invariant). Nemotron Ultra 550 — very weak coder (2 days couldn't finish PXNode dashboard). Never use for code.

These preferences override any generic style in this skill's body. Future sessions start already knowing how this user likes to communicate.

## Local LLM Setup

Model: deepseek-coder-v2-16b-Q4_0.gguf (160k context, Q4_0 quantized). Server: llama-server from llama.cpp b10470 build. Port: Default 8080 (configured in Hermes config.yaml under llamacpp.base_url: http://localhost:8080). Vulkan/AMD flags: -ngl 16 -b q8_0 (for AMD 780M/RADV; without these, CPU-only fallback ~1-3 tok/s). CPU threads: -t 4 (adjust to physical cores; more threads = more tok/s but higher RAM). Context: -c 512 (prompt context; model supports 160k, but inference uses cached context). Startup: llama-server -m /path/to/model.gguf -c 512 -t N -b 32. Shutdown: kill $(pgrep -f llama-server) or systemd service. Hermes integration: Add to config.yaml: llamacpp: name: llama.cpp (DeepSeek-Coder-V2-Lite 16B) base_url: http://localhost:8080 model: deepseek-coder-v2-16b-Q4_0.gguf discover_models: false.

Free-tier vs local: OpenCode Zen free models expire (Qwen 3.6 Plus Free ended Aug 2026, DeepSeek V4 Flash Free ended earlier). Local GGUF model is the only guaranteed-independent approach.

## OpenCode Free Model Lifecycle

Pattern observed: Free models on OpenCode Zen are time-limited, not eternal. Known expirations: Qwen 3.6 Plus Free — retired Aug 12, 2026; DeepSeek V4 Flash Free — promo ended earlier; Nemotron 3.5 Lightning Free — lures users then becomes paid fallback.

What to do when free-tier ends: 1) Switch to another free model (list via /models in OpenCode Desktop); 2) Bring Your Own Key (BYOK) — configure own API key in OpenCode Zen nvidia/ or openrouter/ provider; 3) Use local llama.cpp (the GGUF model already on your machine) — zero cost, zero expiry; 4) Pay Pay-as-you-go in OpenCode Zen.

Never depend on "permanently free" — all OpenCode free models carry the "limited time" caveat.

## Pitfalls

Port mismatch: Hermes config llamacpp.base_url must match actual llama-server port (found: 8080, not 8081). Error: curl: (7) Failed to connect to host.

Model not discovered: discover_models: false must be set if model path is explicit; otherwise Hermes may fail to locate GGUF file.

Free-model overreliance: Don't build production workflow on OpenCode free models — they vanish. Use local GGUF for stability.

CPU vs GPU: Without -ngl 16 -b q8_0 AMD flags, inference falls back to CPU-only (~1-3 tok/s). With Vulkan/RADV on AMD 780M: ~15-20 tok/s.

Session reset: Daily schedule resets chat context; any acquired knowledge must be saved to skill library or memory, not relied on from conversation history.

## References (support files — create under skill directory)

references/llama-cpp-setup.md — detailed hardware+/step-by-step launch guide. references/opencode-free-models.md — tracked expiry dates, BYOK instructions. templates/llama-start.sh — starter script for llama-server with correct flags. templates/opencode-model-check.md — quick check script: curl http://localhost:8081/api/tags.

## Class-Level Note

This skill exists at the class level — it is not a session-specific artifact. Its name local-llm-user-setup describes a category of work, not a one-off fix. Future sessions can load it via skill_view(name='local-llm-user-setup') and find the user's preferences and technical know-how already embedded.

---
*Skill generated from conversation 2026-08-26 with user "Master Inquisitor". Embedded preferences: Russian informal tone, concise answers, local LLM over cloud-free, no fake RC marks.*