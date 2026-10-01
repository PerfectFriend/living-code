#!/usr/bin/env python3
"""
Wrapper for Living Code agents that implements:
1. Retry with fallback models on failure
2. Triggering the next agent in the pipeline upon success
3. Direct llama.cpp HTTP API for local models (bypasses Hermes CLI issues)
"""

import os
import sys
import subprocess
import time
import json
from pathlib import Path

# Add local scripts to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../LivingCode/scripts'))

try:
    import httpx
except ImportError:
    # Will be installed by llm_local.py if needed
    pass


# Local llama.cpp configuration — НЕ используется протоколом Живого Кода.
# Оставлено только для диагностики; путь llama.cpp в движке отключён (см. main()).
LLAMA_CPP_URL = os.environ.get("LLAMA_CPP_URL", "http://localhost:8081/v1/chat/completions")
LLAMA_CPP_MODEL = os.environ.get("LLAMA_CPP_MODEL", "deepseek-coder-v2-16b")

# ═══════════════════════════════════════════════════════════════════════
# БЕЛЫЙ СПИСОК ПРОТОКОЛА ЖИВОГО КОДА (обновлено 01.10.2026 решением владельца)
# Основная модель всех кронов — Space Bunny Alpha (OpenRouter, бесплатная,
# контекст 1M, латентность 2-3 с). Четыре модели NVIDIA остаются разрешёнными
# как фолбэк. Всё остальное запрещено (nemotron, llama.cpp, прочие вендоры).
# ═══════════════════════════════════════════════════════════════════════
ALLOWED_PAIRS = frozenset({
    ("stealth/space-bunny-alpha", "openrouter"),  # основная: все кроны
    ("deepseek-ai/deepseek-v4.1-flash", "nvidia"),  # фолбэк 1
    ("z-ai/glm-5.3", "nvidia"),                     # фолбэк 2
    ("moonshotai/kimi-k3", "nvidia"),               # фолбэк 3
    ("z-ai/glm-5.3-flash", "nvidia"),               # фолбэк 4
})


def call_llama_cpp_direct(
    prompt: str,
    system: str = None,
    temperature: float = 0.1,
    max_tokens: int = 8000,
    timeout: float = 180.0
) -> tuple[int, str, str]:
    """Call llama.cpp server directly via HTTP API. Returns (returncode, stdout, stderr)."""
    
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})
    
    payload = {
        "model": LLAMA_CPP_MODEL,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": False
    }
    
    try:
        with httpx.Client(timeout=timeout) as client:
            response = client.post(
                LLAMA_CPP_URL,
                json=payload,
                headers={"Content-Type": "application/json"}
            )
            response.raise_for_status()
            data = response.json()
            
            if "choices" in data and len(data["choices"]) > 0:
                content = data["choices"][0]["message"]["content"]
                return 0, content, ""
            else:
                return 1, "", f"Unexpected response format: {data}"
                
    except httpx.TimeoutException:
        return 1, "", f"Request timed out after {timeout}s"
    except httpx.HTTPStatusError as e:
        return 1, "", f"HTTP {e.response.status_code}: {e.response.text}"
    except ImportError:
        return 1, "", "httpx not installed. Run: pip install httpx"
    except Exception as e:
        return 1, "", f"Failed to call llama.cpp: {e}"


def run_hermes_agent(prompt, model=None, provider=None):
    """Run hermes agent with given prompt and optional model/provider."""
    cmd = ['hermes', 'chat']
    if model:
        cmd.extend(['-m', model])
    if provider:
        cmd.extend(['--provider', provider])
    cmd.extend(['-q', prompt])  # -q for prompt (query)
    
    print(f"Running: {' '.join(cmd)}")
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
    return result


def trigger_next_cron_job(job_id):
    """Trigger a cron job to run now."""
    if not job_id:
        return
    cmd = ['hermes', 'cron', 'run', job_id]
    print(f"Triggering next cron job: {' '.join(cmd)}")
    result = subprocess.run(cmd, capture_output=True, text=True)
    return result


def main():
    if len(sys.argv) < 4:
        print("Usage: living_code_agent_wrapper.py <prompt> <next_job_id> [model] [provider]")
        sys.exit(1)
    
    prompt = sys.argv[1]
    next_job_id = sys.argv[2] if sys.argv[2] != 'None' else None
    model = sys.argv[3] if len(sys.argv) > 3 and sys.argv[3] != 'None' else None
    provider = sys.argv[4] if len(sys.argv) > 4 and sys.argv[4] != 'None' else None
    
    # Ensure Russian language enforcement
    russian_instruction = "\n\nВажно: Всё общение и отчёты должны вестись исключительно на русском языке. Не используй английский."
    if russian_instruction not in prompt:
        prompt = prompt + russian_instruction
    
    # ═══════════════════════════════════════════════════════════════════
    # БЕЛЫЙ СПИСОК ПРОТОКОЛА ЖИВОГО КОДА (обновлено 01.10.2026): основная
    # модель — Space Bunny Alpha (OpenRouter); NVIDIA-четвёрка — фолбэк.
    # Ветка локального llama.cpp отключена: это запрещённый провайдер.
    # ═══════════════════════════════════════════════════════════════════
    DEFAULT_PAIR = ("stealth/space-bunny-alpha", "openrouter")
    model = model or DEFAULT_PAIR[0]
    provider = provider or DEFAULT_PAIR[1]
    if (model, provider) not in ALLOWED_PAIRS:
        print(f"⛔ Пара '{model}' / '{provider}' ЗАПРЕЩЕНА протоколом Живого Кода. "
              f"Разрешены: {sorted(f'{m} ({p})' for m, p in ALLOWED_PAIRS)}. Роль не выполнена.")
        sys.exit(2)

    # Цепочка фолбэков = только белый список; основная модель первая.
    fallback_chain = sorted(ALLOWED_PAIRS, key=lambda mp: 0 if mp[0].startswith("stealth/space-bunny") else 1)
    fallback_chain.remove((model, provider))
    fallback_chain.insert(0, (model, provider))
    
    last_error = None
    for attempt, (m, p) in enumerate(fallback_chain, 1):
        print(f"Attempt {attempt}: Trying model={m}, provider={p} via Hermes")
        result = run_hermes_agent(prompt, model=m, provider=p)
        
        if result.returncode == 0:
            print("Success with Hermes!")
            print(result.stdout)
            # If there's a next job, trigger it
            if next_job_id:
                trigger_result = trigger_next_cron_job(next_job_id)
                if trigger_result.returncode == 0:
                    print(f"Triggered next job {next_job_id}")
                else:
                    print(f"Failed to trigger next job: {trigger_result.stderr}")
            sys.exit(0)
        else:
            last_error = result.stderr
            print(f"Attempt failed: {last_error}")
            time.sleep(2)
    
    # All attempts failed
    print(f"All fallback attempts failed. Last error: {last_error}")
    sys.exit(1)


if __name__ == '__main__':
    main()