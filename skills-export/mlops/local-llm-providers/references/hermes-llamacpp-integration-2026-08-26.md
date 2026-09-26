# Hermes + llama.cpp Integration — Current Session (2026-08-26)

## Working Config (опенкод-фрил + локальная llama как fallback)

```yaml
# ~/.hermes/config.yaml
model:
  default: laguna-s-2.1-free
  provider: opencode-free
  context_length: 65536
providers:
  llamacpp:
    name: "llama.cpp (DeepSeek-Coder-V2-Lite 16B)"
    base_url: http://localhost:8082    # ← ПРОКСИ, а не 8081!
    model: deepseek-coder-v2-16b
    discover_models: false            # Ключевой фикс discovery-бага
    enabled: false                    # ← выключено, llama не стартуем вручную
    context_length: 65536
```

## The b10470 Discovery Bug (Решено через прокси)

**Проблема:** llama.cpp b10470 рекламирует `n_ctx: 32768` в `/v1/models`, даже при `-c 65536`.  
**Следствие:** Hermes Agent (и CLI) падают на init: `"request exceeds the available context size (32768)"`.

**Решение:** Python-прокси `llama-proxy.py` на порту `:8082`, который:
- Прокидывает все POST/GET на `:8081`
- **Переписывает** `n_ctx: 65536` в ответе `/v1/models`
- Добавлен в `llama-server-start.sh` как автостарт

```bash
# llama-server-start.sh — финал
./llama-server -m model.gguf -c 65536 \
    --timeout 300 \          # ← не зависает навечно
    --parallel 2 --port 8081
# → авто-стартует llama-proxy.py на :8082
```

> ⚠️ Если `--timeout` убрать — сервер зависнет навечно на любом токене, приходится ручками kill -9.

## Key Rotation (restore-llm-keys / monitor_llm_keys.sh)

Скрипт `/home/thomas/.hermes/scripts/monitor_llm_keys.sh`:
- Парсит `/home/thomas/Documents/ObsidianVault/LLM-API-KEYS.md` (`nvapi-*` + `sk-*`)
- Добавляет новые ключи через `hermes auth add`
- **Ротация exhaustion:** каждый запуск `hermes auth reset nvidia / opencode-zen`
- Генерирует `.md`-отчёт для Telegram

**ВАЖНЫЙ ФИКС (26.08.2026):**  
`grep -c "api_key manual"` считает header + env-ключи → ложное срабатывание "лишних credentials" → скрипт удалял бы реальные ключи.

```diff
- nvidia_count=$(... | grep -c "api_key manual" || echo 0)
+ nvidia_count=$(... | grep -E "api_key manual" | grep -v "env:" | grep -c "#")
```

## CLI-сокращения для оперативы

```bash
# Ручная ротация exhaustion (если 429 на всех):
hermes auth reset nvidia
hermes auth reset opencode-zen

# Быстрая проверка:
curl -s http://localhost:8081/health      # llama direct
curl -s http://localhost:8082/health      # proxy
hermes auth list opencode-zen | grep -v env | wc -l
```

## Hardware Notes (AMD 780M)
- deepseek-coder-v2-16b Q4_0 = 13 GB (в fits в 8GB VRAM → CPU offload, ~8-9 tok/s)
- `--timeout 300` вместо `--mlock` — чтобы не OOM при burst

## See Also
- `references/llm-keys-format.md` — формат LLM-API-KEYS.md
- `references/monitor_script.md` — комментарии к monitor_llm_keys.sh
