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


# Local llama.cpp configuration
LLAMA_CPP_URL = os.environ.get("LLAMA_CPP_URL", "http://localhost:8081/v1/chat/completions")
LLAMA_CPP_MODEL = os.environ.get("LLAMA_CPP_MODEL", "deepseek-coder-v2-16b")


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
    
    # Determine which execution path to use
    use_local_llama = (provider == "llamacpp" or model == "deepseek-coder-v2-16b")
    
    if use_local_llama:
        print(f"Using LOCAL llama.cpp: {LLAMA_CPP_MODEL} @ {LLAMA_CPP_URL}")
        # Health check first
        try:
            with httpx.Client(timeout=5.0) as client:
                resp = client.get(LLAMA_CPP_URL.replace("/v1/chat/completions", "/health"))
                if resp.status_code != 200 or resp.json().get("status") != "ok":
                    print("❌ llama.cpp server health check failed, falling back to Hermes")
                    use_local_llama = False
        except Exception as e:
            print(f"❌ llama.cpp health check error: {e}, falling back to Hermes")
            use_local_llama = False
    
    if use_local_llama:
        # Try local llama.cpp first
        print("Attempt 1: LOCAL llama.cpp (deepseek-coder-v2-16b)")
        result_code, stdout, stderr = call_llama_cpp_direct(prompt, temperature=0.1, max_tokens=8000)
        
        if result_code == 0:
            print("Success with local llama.cpp!")
            print(stdout)
            # If there's a next job, trigger it
            if next_job_id:
                trigger_result = trigger_next_cron_job(next_job_id)
                if trigger_result.returncode == 0:
                    print(f"Triggered next job {next_job_id}")
                else:
                    print(f"Failed to trigger next job: {trigger_result.stderr}")
            sys.exit(0)
        else:
            print(f"Local llama.cpp failed: {stderr}, falling back to Hermes chain...")
    
    # Fallback chain for Hermes (cloud models)
    fallback_chain = [
        ('nvidia/nemotron-3-super-120b-a12b', 'nvidia'),
        ('nvidia/nemotron-3.5-lightning-30b-a3b', 'nvidia'),
        ('nvidia/nemotron-4-340b', 'nvidia'),
    ]
    
    # If model/provider specified and not local, use that as first in chain
    if model and provider and not use_local_llama:
        if (model, provider) not in fallback_chain:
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