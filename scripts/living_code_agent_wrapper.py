#!/usr/bin/env python3
"""
Wrapper for Living Code agents that implements:
1. Retry with fallback models on failure
2. Triggering the next agent in the pipeline upon success
3. Direct llama.cpp HTTP API for local models (bypasses Hermes CLI issues)
"""

import os
import re
import sys
import shutil
import subprocess
import time
import json
from datetime import datetime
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
# БЕЛЫЙ СПИСОК ПРОТОКОЛА ЖИВОГО КОДА (обновлено 03.10.2026 решением владельца)
# Только два семейства: Space Bunny / Muse у живых провайдеров как основная
# очередь, NVIDIA-четвёрка как гарантированный хвост. Всё остальное запрещено
# (nemotron, llama.cpp, ollama, мёртвые Muse — см. HISTORICALLY_DEAD).
# ═══════════════════════════════════════════════════════════════════════
ALLOWED_PAIRS = frozenset({
    ("space-bunny-free", "opencode-zen"),              # ✓200 — дефолт Hermes, свой пул
    ("space-bunny-alpha", "kiosapi"),                 # ✓200 — своя квота kiosapi
    ("muse-spark-1.3-contributor", "kiosapi"),        # ✓200 — резерв kiosapi
    ("stealth/space-bunny-alpha", "openrouter"),      # ✓200, но 1000/сутки
    # ── NVIDIA, поколение nemotron-3.x / stepfun / muse-glimmer ──────────────
    # Старый запрет nemotron («119 с на первый токен») относился к прежнему
    # поколению; замер живьём 22.10.2026 (прямой POST, три прогона) снял его:
    ("nvidia/nemotron-3-ultra-550b-a55b", "nvidia"),   # ✓ 0.9–17 с, content всегда; hermes chat 6 с
    ("stepfun-ai/step-5-preview", "nvidia"),           # ✓ 2–23 с, лаконичный (55 ток.)
    ("nvidia/nemotron-3-nano-omni-30b-a3b-reasoning", "nvidia"),  # ✓ 0.9–5.9 с, агентный
    ("meta/muse-glimmer-30b", "nvidia"),               # ✓ 4.5–12.5 с, творческий
    ("nvidia/nemotron-3.5-lightning-30b-a3b", "nvidia"),  # ✓ 0.5–5.9 с, content только при max_tokens≥512
    ("z-ai/glm-5.3-flash", "nvidia"),                  # ✓200 'OK' — единственный с logprobs (decider)
    ("nvidia/nemotron-3.5-super-vl-120b-a12b", "nvidia"),  # ✓ 0.8–8 с; thinking гасится в hermes, финал чист;
                                                      #   по умолчанию думает (текст в reasoning_content) —
                                                      #   для ролей проверки/аудита по приказу владельца 22.10
    # moonshotai/kimi-k3 удалён 21.10.2026: HTTP 410 «end of life 2026-10-15».
    # deepseek-ai/deepseek-v4.1-flash выведен 21.10.2026 по приказу владельца
    # («не deepseek, а GLM 5.3 везде ставь») — жив, но медленнее; не возвращать.
    ("z-ai/glm-5.3", "nvidia"),                       # хвост: 6 с на коротких, 120–150 с таймаут на ≥128 ток.
})

# Удалённые по решению владельца 03.10.2026 — проверены запросом, не по списку.
# Держим списком, чтобы никто не вернул их в пул:
#   muse-spark-1.1              codecraft   → HTTP 502
#   muse-spark-1.2/1.3-contributor-free  opencode-zen → HTTP 403 вне OpenCode CLI
#   meta/muse-spark-1.2/1.3     openrouter  → HTTP 403 до 18+ подтверждения
HISTORICALLY_DEAD = frozenset({
    ("muse-spark-1.1", "codecraft"),
    ("muse-spark-1.2-contributor-free", "opencode-zen"),
    ("muse-spark-1.3-contributor-free", "opencode-zen"),
    ("meta/muse-spark-1.2", "openrouter"),
    ("meta/muse-spark-1.3", "openrouter"),
})
assert not (ALLOWED_PAIRS & HISTORICALLY_DEAD), "мёртвая модель попала в белый список"

# Пул быстрых бесплатных моделей. У КАЖДОЙ СВОЯ суточная квота (у OpenRouter —
# 1000 запросов, limit_source: openrouter_free_tier_daily, суффикс с именем
# модели). Раньше все кроны сидели на одной Space Bunny и выжигали её квоту
# за часы — после чего КАЖДЫЙ крон получал 429 и висел в таймауте. Ротация
# по пулу умножает суточный запас. nemotron вычищен: opencode-zen отдаёт 402
# «Insufficient account funds» на платные nemotron-3.x, NVIDIA отдаёт 119 с на
# первый токен. Вместо них — резервные space-bunny/muse с ДРУГИХ провайдеров:
# у каждого своя квота, выжигание одной не роняет остальных.
# Приказ владельца 21.10.2026: ВСЕ роли — GLM 5.3 (z-ai/glm-5.3) @ NVIDIA.
# Заменяет DeepSeek v4.1 flash: живой тест 21.10 — GLM ответил за 63 с (холодный
# старт) и 28 с (тёплый), DeepSeek висел 600 с и умирал на KeyboardInterrupt.
# Пул NVIDIA-only: мёртвые space-bunny/muse/qwen ВЫВЕДЕНЫ из ротации — прогон
# LV-coder-project1 03:00 20.10 сжёг 3421с бюджета на таймаутах мёртвых эндпоинтов,
# не добравшись до живого хвоста. Пары остаются в ALLOWED_PAIRS: вернутся к жизни —
# вернуть их сюда ПОСЛЕ хвоста NVIDIA, не первой строкой.
FREE_POOL = (
    # Карта назначений 22.10.2026 — замер живьём (reports/nvidia_free_models_speed_2026-10-21.md):
    # первичная nemotron-3-ultra — самая надёжная из живых (0.9–17 с, content всегда непуст);
    # glm-5.3 (бывшая первичная по приказу 21.10.2026) опущена в хвост: на ответах ≥128 ток.
    # стабильно таймаут 120–150 с — именно это валило ночные прогоны 20.10.
    ("nvidia/nemotron-3-ultra-550b-a55b", "nvidia"),   # страховка кодеров (0.9–17 с, content всегда непуст)
    ("nvidia/nemotron-3.5-super-vl-120b-a12b", "nvidia"),  # проверки/аудит (приказ 22.10 вечера): 0.8–8 с
    ("stepfun-ai/step-5-preview", "nvidia"),           # короткие вердикты: продюсер, супервизор
    ("nvidia/nemotron-3-nano-omni-30b-a3b-reasoning", "nvidia"),  # агентные роли с инструментами: искатель
    ("meta/muse-glimmer-30b", "nvidia"),               # творческие: ночной художник, ночной музыкант
    ("nvidia/nemotron-3.5-lightning-30b-a3b", "nvidia"),  # массовые простые задачи (reasoning-тяжёлая)
    ("z-ai/glm-5.3-flash", "nvidia"),                  # logprobs-утилита + запасной фолбэк
    # moonshotai/kimi-k3 удалён 21.10.2026: HTTP 410 «end of life 2026-10-15»
    # (проверено живым запросом). Больше в пул не возвращать.
    ("z-ai/glm-5.3", "nvidia"),                        # хвост: только сверхкороткие ответы
)

# ── Бюджет квоты Space Bunny ────────────────────────────────────────────
# У OpenRouter free-tier суточный лимит 1000 запросов на free-модели
# (X-RateLimit-Limit: 1000, limit_source: openrouter_free_tier_daily).
# Рой его выжигает за часы, после чего ВСЕ роли получают HTTP 429 и висят
# в таймаутах. Поэтому: получив 429, движок запоминает момент сброса квоты
# и до него идёт сразу в локальную модель, не тратя время на мёртвый путь.
BUDGET_STATE = Path.home() / ".hermes/cron/lv_provider_budget.json"


# Таймаут одного вызова агента. ВАЖНО: он обязан быть заметно МЕНЬШЕ
# лимита самого крона (cron script_timeout_seconds = 3600 — это ЖЁСТКИЙ
# максимум), иначе внешний процесс убивается раньше, чем отработает цепочка
# фолбэков. Провайдеры получают таймаут из PROVIDER_TIMEOUTS (см. ниже).
# При старом 1800 s первая модель съедала весь лимит крона, и следующие
# 4 фолбэка не запускались вовсе — отсюда «Script timed out after 3600s».
#
# Задача кодера (10 циклов эволюции) физически не укладывается в 600 s:
# прогоны 2026-10-02 20:08–20:53 честно отработали все 5 моделей и умерли
# на таймауте каждую. Поэтому таймаут считается от бюджета крона и делится
# между моделями, с приоритетом основной (openrouter — единственный
# провайдер, подтверждённый живым: nvidia-модели отвечают, но 53 s на
# «скажи OK» означают ~40+ минут на 10 циклов и не влезают в крон).
# Абсолютный путь к hermes: кроны запускаются с пустым/минимальным PATH,
# из-за чего `hermes` раньше не находился (FileNotFoundError).
# Фолбэк-кандидаты: реальные места установки на этой машине
# (~/.hermes/venv/bin/hermes не существует — мёртвый путь убран 23.10.2026).
def _resolve_hermes_bin() -> str:
    found = shutil.which("hermes")
    if found:
        return found
    for _cand in (
        "/home/thomas/.local/bin/hermes",
        "/home/thomas/.hermes/hermes-agent/.hermes/bin/hermes",
    ):
        if os.path.isfile(_cand) and os.access(_cand, os.X_OK):
            return _cand
    return "/home/thomas/.local/bin/hermes"


HERMES_BIN = _resolve_hermes_bin()

# Задача кодера — ОДИН цикл эволюции за запуск (45–60 мин по замыслу
# владельца), а не 10 циклов. Таймаут считается от бюджета запуска;
# жёсткий максимум — cron.script_timeout_seconds (config.yaml, дефолт
# 3600; поднят до 14400 = 4 ч, см. `hermes config set`), и внешний процесс
# убивается РАНЬШЕ, чем отработает цепочка фолбэков.
# Прогон 2026-10-02 20:08–20:53 отработал все модели и умер на таймауте
# каждую — потому что задача была «10 циклов», что в 3600 s не влезает.
CRON_BUDGET = int(os.environ.get("LIVING_CODE_CRON_BUDGET", "13800"))


# Таймаут на один прогон агента — по классу провайдера, а не «бюджет поделить
# на всех». Провайдеры слишком разные: Space Bunny отвечает за секунды,
# локальная модель — за десятки секунд, NVIDIA — за минуты.
# Под ОДИН цикл: основной провайдер обязан получить достаточно на полный
# цикл (код + тест + коммит + отчёт), остальным — меньше, они только
# подстраховка на случай, если основной не ответил.
PROVIDER_TIMEOUTS = {
    "openrouter": 3300,  # 55 мин — хватает на полный цикл, это основная модель
    "opencode-zen": 3300,  # 55 мин — длинные прогоны допустимы
    "nvidia": 2700,       # 45 мин = слот ролей; 1200 резало РАБОТАЮЩИХ агентов
                          # (кодер 03:00 20.10 правил файлы и был убит на 1200-й секунде)
}


def agent_timeout_for(provider: str) -> int:
    """Таймаут прогона для конкретного провайдера (с учётом env-переопределения)."""
    default = PROVIDER_TIMEOUTS.get(provider, 600)
    return int(os.environ.get("LIVING_CODE_AGENT_TIMEOUT", default))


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


def load_budget_state() -> dict:
    """Состояние квоты провайдеров (когда Space Bunny снова оживёт)."""
    try:
        return json.loads(BUDGET_STATE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_budget_state(state: dict) -> None:
    try:
        BUDGET_STATE.parent.mkdir(parents=True, exist_ok=True)
        BUDGET_STATE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception as e:
        print(f"не удалось сохранить бюджет: {e}")


def quota_exhausted(state: dict, model: str) -> bool:
    """Исчерпана ли сейчас суточная квота КОНКРЕТНОЙ модели пула.

    Квоты у бесплатных моделей OpenRouter независимые (в ошибке лимит
    подписан именем модели: free-models-per-day-<model>), поэтому состояние
    ведём по каждой модели отдельно — иначе одна выжженная модель глушила бы
    весь пул.
    """
    entry = (state.get("models") or {}).get(model)
    if not entry:
        return False
    try:
        return time.time() < float(entry.get("until") or 0)
    except Exception:
        return False


def mark_quota_exhausted(model: str, output: str) -> float:
    """Помечает квоту модели исчерпанной; возвращает момент сброса (epoch).

    Сброс берём из заголовка X-RateLimit-Reset, если он есть в выводе,
    иначе — ближайшая полночь UTC (стандартный сброс free-tier).
    """
    reset = None
    try:
        m = re.search(r'X-RateLimit-Reset"?\s*:\s*"?(\d{9,13})', output)
        if m:
            raw = int(m.group(1))
            reset = raw / 1000.0 if raw > 10**11 else float(raw)
    except Exception:
        pass
    if not reset:
        now = time.time()
        reset = (now // 86400 + 1) * 86400  # ближайшая полночь UTC
    state = load_budget_state()
    models = state.setdefault("models", {})
    models[model] = {"until": reset, "marked_at": time.time(),
                     "reason": "HTTP 429 free-models-per-day"}
    save_budget_state(state)
    return reset


def is_quota_error(text: str) -> bool:
    """Суточная квота выжжена (а НЕ кратковременный троттлинг).

    Важно различать: OpenRouter отдаёт 429 и когда исчерпана СУТОЧНАЯ квота
    (в теле есть 'free-models-per-day' — тогда модель мертва до полуночи UTC),
    и когда сработал per-minute лимит (это проходит за секунды). Раньше
    движок помечал суточно-мёртвой любую модель, поймавшую троттлинг, и
    глушил работоспособные модели до конца суток.
    """
    t = (text or "").lower()
    return "free-models-per-day" in t


def run_hermes_agent(prompt, model=None, provider=None, timeout=None, skills=None):
    """Run hermes agent with given prompt and optional model/provider.

    ВАЖНО: любой сбой возвращается как CompletedProcess с ненулевым
    returncode, а НЕ бросается наружу. Иначе TimeoutExpired/FileNotFoundError
    убивают процесс ворпера до того, как отработает цепочка фолбэков,
    и следующий агент в конвейере не триггерится никогда.

    skills: список имён скиллов, которые нужно ПРЕДЗАГРУЗИТЬ агенту
    (`hermes chat -s`), чтобы он умел работать ими без поиска по каталогу.
    Флаг повторяемый: -s obsidian -s agent-reach.
    """
    cmd = [HERMES_BIN, 'chat']
    if model:
        cmd.extend(['-m', model])
    if provider:
        cmd.extend(['--provider', provider])
    for sk in (skills or []):
        cmd.extend(['-s', sk])
    cmd.extend(['-q', prompt])  # -q for prompt (query)

    timeout = timeout or agent_timeout_for(provider or "openrouter")
    print(f"Running (timeout {timeout}s, skills={list(skills or []) or '—'}): "
          f"hermes chat -m {model} --provider {provider}")
    started = time.time()
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        msg = (f"TIMEOUT after {timeout}s: model={model} provider={provider}. "
               f"Переход к следующей модели в цепочке фолбэков.")
        print(msg)
        return subprocess.CompletedProcess(cmd, 124, "", msg)
    except FileNotFoundError:
        msg = (f"hermes не найден в PATH (cwd={os.getcwd()}, PATH={os.environ.get('PATH','')[:200]}). "
               f"Абсолютный путь к бинарю: {HERMES_BIN}")
        print(msg)
        return subprocess.CompletedProcess(cmd, 127, "", msg)
    except Exception as e:
        msg = f"{type(e).__name__}: {e} (прошло {time.time()-started:.0f}s)"
        print(msg)
        return subprocess.CompletedProcess(cmd, 1, "", msg)


def trigger_next_cron_job(job_id):
    """Запустить следующее задание крона в фоне, НЕ дожидаясь его конца.

    Исторически здесь стоял subprocess.run(..., timeout=120). Это ломало всю
    цепочку: hermes cron run выполняет задание СИНХРОННО (агент работает
    десятки минут), поэтому на 120-й секунде Python убивал только что
    запущенного Аудитора — тот успевал стартовать и молча умирал. Кодер
    затем рапортовал «цепочка отработана», а аудита в журнале не было.

    Теперь next-job стартует ОТДЕЛЕННЫМ процессом и не связан с таймаутом
    кодера: кодер закончил свой слот — цепочка ещё работает.
    """
    if not job_id or job_id == "None":
        return None
    cmd = [HERMES_BIN, 'cron', 'run', job_id]
    # 20.10.2026: once-job цепочки после первого же прогона уходит в
    # state=completed (terminal), и `cron run` отказывает навсегда:
    # "Cannot run: job ... is completed (terminal)". Ровно так же
    # отказывает выключенный once-job ("Job is paused/disabled; resume
    # it before running" — лог 19.10 23:57). Оба случая лечатся
    # штатным re-arm: `hermes cron resume <id> --run-now` (создаёт новое
    # вхождение и ставит его на ближайший тик).
    try:
        import json as _json
        with open(os.path.expanduser('~/.hermes/cron/jobs.json')) as fh:
            reg = _json.load(fh)
        jobs_list = reg.get('jobs', []) if isinstance(reg, dict) else reg
        tgt = next((j for j in (jobs_list or []) if j.get('id') == job_id), None)
        if tgt and (tgt.get('schedule') or {}).get('kind') == 'once':
            if tgt.get('state') in ('completed', 'error') or not tgt.get('enabled'):
                cmd = [HERMES_BIN, 'cron', 'resume', job_id, '--run-now']
    except Exception as e:
        print(f"registry pre-check failed ({type(e).__name__}: {e}); using cron run")
    print(f"Triggering next cron job (background): {' '.join(cmd)}")
    log_path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        f"trigger_{job_id}.log")
    try:
        with open(log_path, "wb") as log_fh:
            return subprocess.Popen(
                cmd,
                stdout=log_fh,
                stderr=subprocess.STDOUT,
                start_new_session=True,  # не убивается вместе с кодером
            )
    except Exception as e:
        print(f"Failed to spawn next job: {type(e).__name__}: {e}")
        return None


TG_SEND_PY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tg_send.py")
# Отчёты слотов кладём файлами сюда (владелец получает .md документом, не текстом).
REPORTS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "reports")


def apply_target_env(target: str) -> None:
    """Перевести 'telegram:<chat>:<thread>' из обёрток в переменные tg_send.py."""
    if not target.startswith("telegram:"):
        return
    parts = target.split(":")
    if len(parts) >= 2 and parts[1]:
        os.environ["TG_CHAT_ID"] = parts[1]
    if len(parts) >= 3 and parts[2]:
        os.environ["TG_THREAD_ID"] = parts[2]


def extract_slot_report(agent_stdout: str) -> str:
    """Выдрать структурированный отчёт слота из вывода агента.

    Контракт кодера (п.7 промпта): последнее сообщение — блок
    'СДЕЛАНО ЗА ЧАС / ПЛАН НА СЛЕДУЮЩИЙ ЧАС / ИЗМЕНЕНИЯ В КОДЕ / ПРОВЕРКА КОДА'.
    Hermes добивает вывод служебным футером ('Resume this session', 'Session:',
    линия из '─') — режем по нему, иначе в Telegram уедет мусор. Контракта нет
    (слот сорвался иначе) — отдаём хвост 3500 символов, чтобы отчёт всё равно был.
    """
    text = (agent_stdout or "").strip()
    if not text:
        return ""
    idx = text.rfind("СДЕЛАНО ЗА ЧАС")
    if idx == -1:
        return text[-3500:]
    block = text[idx:]
    for marker in ("\n────", "\nResume this session", "\nSession:"):
        pos = block.find(marker)
        if pos != -1:
            block = block[:pos]
    return block.strip()[-3500:]


def deliver_role_digest(agent_stdout: str, model: str = "") -> None:
    """Отчёт слота роли: MD-файл (+PNG-превью) документом в Telegram-топик 252.

    Главное правило владельца (23.10.2026, «давай только главное правило»):
    отчёты кодеров СНАЧАЛА пишутся в MD-файл (лучше с красивой картинкой),
    и затем файл отправляется в группу 252. Отправляем от бота GodModeCoder
    (@node2report_bot, токен в ~/.hermes/.env — tg_send.py без явного токена
    взял бы профиль thomas, это не тот бот). Резерв тоже файловый (hermes send
    MEDIA:): текстовые отчёты владельцем ЗАПРЕЩЕНЫ (23.10.2026). Неуспех
    доставки не валит забег.
    """
    target = os.environ.get("LIVING_CODE_TELEGRAM",
                            "telegram:-1004431090317:252").strip()
    apply_target_env(target)
    label = os.environ.get("LIVING_CODE_ROLE", "Роль Живого Кода")
    body = extract_slot_report(agent_stdout)
    if not body:
        body = "(пустой вывод модели — слот прошёл без текстового итога)"

    md_path = _write_report_md(body, label, model)
    png_path = _render_report_png(md_path, body, label, model) if md_path else None

    token = _godmodecoder_token()
    if md_path and token and os.path.exists(TG_SEND_PY):
        env = dict(os.environ, TG_BOT_TOKEN=token)
        cap = f"🛠 {label} — отчёт слота · {model or '—'}"
        try:
            proc = subprocess.run([sys.executable, TG_SEND_PY, f"MEDIA:{md_path}", cap],
                                  capture_output=True, text=True, timeout=90, env=env)
            if proc.returncode == 0:
                print(f"[telegram] MD-отчёт доставлен ({label}) "
                      f"{(proc.stdout or '').strip().splitlines()[-1:][0] if (proc.stdout or '').strip() else ''}".rstrip())
            else:
                print(f"[telegram] MD-документ не ушёл ({label}): "
                      f"{(proc.stderr or proc.stdout or '').strip()[-300:]}")
                proc = None
            if proc is not None and proc.returncode == 0 and png_path:
                r2 = None
                for attempt, delay in enumerate((2, 5), start=1):
                    time.sleep(delay)
                    try:
                        r2 = subprocess.run([sys.executable, TG_SEND_PY, f"PHOTO:{png_path}",
                                             f"превью — {label}"],
                                            capture_output=True, text=True, timeout=90, env=env)
                    except Exception as e2:  # noqa: BLE001
                        print(f"[telegram] PNG-превью, попытка {attempt}: "
                              f"{type(e2).__name__}: {e2}")
                        continue
                    if r2.returncode == 0:
                        break
                    # 429 Too Many Requests — Telegram душит серию; ретрай с паузой
                    if "429" in (r2.stderr or "") and attempt == 1:
                        continue
                print(f"[telegram] PNG-превью: "
                      f"{'доставлено' if (r2 and r2.returncode == 0) else 'не ушло: ' + ((r2.stderr if r2 else '') or '').strip()[-200:]}")
            if proc is not None and proc.returncode == 0:
                return
        except Exception as e:  # noqa: BLE001 — доставка не должна ломать забег
            print(f"[telegram] ошибка документ-канала ({type(e).__name__}: {e})")

    # Резерв: ТОЛЬКО файловый канал. Владелец (23.10.2026) запретил текстовые
    # отчёты кронов — документ уйдёт через hermes send MEDIA:, даже если
    # tg_send.py недоступен. Если не уходит и он — отчёт остаётся файлом
    # на диске (REPORTS_DIR), текст не шлём никогда.
    if md_path and os.path.exists(md_path):
        _send_report_file(md_path, target,
                          f"🛠 {label} — отчёт слота · {model or '—'}", label)


def _send_report_file(md_path: str, target: str, caption: str, label: str) -> None:
    """Доставить отчёт-ФАЙЛ документом: tg_send.py (бот GodModeCoder) → hermes send MEDIA:.

    Текстовые отчёты владельцем запрещены (23.10.2026: «только файлы») —
    сюда передаётся ПУТЬ, а не текст. Неуспех доставки не бросает исключений:
    файл остаётся в REPORTS_DIR, забегу не мешает.
    """
    token = _godmodecoder_token()
    if token and os.path.exists(TG_SEND_PY):
        env = dict(os.environ, TG_BOT_TOKEN=token)
        try:
            proc = subprocess.run([sys.executable, TG_SEND_PY, f"MEDIA:{md_path}", caption],
                                  capture_output=True, text=True, timeout=90, env=env)
            if proc.returncode == 0:
                tail = (proc.stdout or "").strip().splitlines()
                print(f"[telegram] MD-отчёт доставлен ({label}) "
                      f"{tail[-1] if tail else ''}".rstrip())
                return
            print(f"[telegram] MD-документ не ушёл ({label}): "
                  f"{(proc.stderr or proc.stdout or '').strip()[-300:]}")
        except Exception as e:  # noqa: BLE001 — доставка не должна ломать забег
            print(f"[telegram] MD-канал упал ({label}): {type(e).__name__}: {e}")
    try:
        alt = subprocess.run([HERMES_BIN, "send", "--to", target, f"MEDIA:{md_path}"],
                             capture_output=True, text=True, timeout=90)
        if alt.returncode == 0:
            print(f"[telegram] MD-отчёт доставлен резервом hermes send ({label})")
            return
        print(f"[telegram] резерв hermes send не доставил ({label}), "
              f"rc={alt.returncode}: {(alt.stderr or alt.stdout or '').strip()[-300:]}")
    except Exception as e:  # noqa: BLE001
        print(f"[telegram] резерв hermes send упал ({label}): {type(e).__name__}: {e}")
    print(f"[report] отчёт остался файлом на диске: {md_path}")


def _write_report_md(body: str, label: str, model: str, failed: bool = False):
    """MD-файл отчёта (или провала слота) в каталоге отчётов; None при ошибке записи."""
    reports_dir = os.environ.get("LIVING_CODE_REPORTS_DIR",
                                 "/home/thomas/LivingCode/reports")
    ts = datetime.now().strftime("%Y%m%d-%H%M")
    slug = re.sub(r"[^\w-]+", "-", label.lower()).strip("-") or "role"
    path = os.path.join(reports_dir, f"{slug}{'-FAIL' if failed else ''}-{ts}.md")
    try:
        os.makedirs(reports_dir, exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(f"# {'❌ Провал слота' if failed else '🛠 Отчёт'} — {label}\n\n")
            fh.write(f"**Модель:** {model or '—'} · **Когда:** "
                     f"{datetime.now().strftime('%d.%m.%Y %H:%M')}\n\n---\n\n")
            fh.write(body + "\n")
        print(f"[report] MD записан: {path}")
        return path
    except OSError as e:
        print(f"[report] MD НЕ записан ({e})")
        return None


def _godmodecoder_token():
    """Токен бота GodModeCoder (@node2report_bot) из ~/.hermes/.env. Не печатать!"""
    path = os.path.join(os.path.expanduser("~"), ".hermes", ".env")
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if line.startswith("TELEGRAM_BOT_TOKEN="):
                    return line.strip().split("=", 1)[1].strip()
    except OSError:
        pass
    return None


def _render_report_png(md_path: str, body: str, label: str, model: str):
    """PNG-превью отчёта через headless chromium; None — если рендер не удался."""
    chrome = os.environ.get("CHROME_BIN") or shutil.which("chromium") \
        or shutil.which("google-chrome") or shutil.which("chromium-browser")
    if not chrome or not body:
        return None
    html_path = md_path[:-3] + ".html"
    png_path = md_path[:-3] + ".png"
    try:
        with open(html_path, "w", encoding="utf-8") as fh:
            fh.write(_report_html(body, label, model))
        est_h = max(900, min(8000, 320 + 26 * (body.count("\n") + 12)))
        subprocess.run(
            [chrome, "--headless=new", "--no-sandbox", "--disable-gpu",
             "--disable-dev-shm-usage", "--hide-scrollbars",
             f"--screenshot={png_path}", f"--window-size=1000,{est_h}",
             "file://" + html_path],
            capture_output=True, timeout=120)
        if os.path.exists(png_path) and os.path.getsize(png_path) > 5000:
            print(f"[report] PNG-превью: {png_path}")
            return png_path
    except Exception as e:  # noqa: BLE001 — превью опционально
        print(f"[report] PNG-превью не удалось ({type(e).__name__}: {e})")
    return None


def _report_html(body: str, label: str, model: str) -> str:
    """Мини-конвертер отчёта в самодостаточный HTML (тёмная тема, без сети)."""
    import html as _html
    out, in_code = [], False
    for raw in body.split("\n"):
        esc = _html.escape(raw)
        if esc.startswith("```"):
            out.append("</pre>" if in_code else "<pre>")
            in_code = not in_code
            continue
        if in_code:
            out.append(esc)
        elif esc.startswith("### "):
            out.append(f"<h3>{esc[4:]}</h3>")
        elif esc.startswith("## "):
            out.append(f"<h2>{esc[3:]}</h2>")
        elif esc.startswith("# "):
            out.append(f"<h1>{esc[2:]}</h1>")
        elif esc.startswith(("- ", "* ")):
            out.append(f"<li>{esc[2:]}</li>")
        elif esc.strip() in ("---", "***"):
            out.append("<hr>")
        else:
            out.append(f"<p>{esc or '&nbsp;'}</p>")
    content = "\n".join(out)
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
body{{background:#0d1117;color:#e6edf3;font-family:-apple-system,'Segoe UI',Roboto,
'Fira Sans',sans-serif;margin:0;padding:28px 34px;width:932px}}
h1{{color:#58a6ff;font-size:26px;margin:0 0 6px}}
h2{{color:#79c0ff;font-size:20px;border-bottom:1px solid #21262d;padding-bottom:6px}}
h3{{color:#a5d6ff;font-size:16px}} pre{{background:#161b22;border:1px solid #30363d;
border-radius:8px;padding:14px;font-family:'JetBrains Mono',Consolas,monospace;
font-size:13px;white-space:pre-wrap;color:#d2a8ff;overflow:hidden}}
p{{margin:6px 0;line-height:1.5;font-size:14px}} hr{{border:0;border-top:1px solid #21262d}}
li{{margin:3px 0;font-size:14px}} .meta{{color:#8b949e;font-size:12px;margin-bottom:14px}}
</style></head><body>
<div class="meta">GodModeCoder · Живой Код · {model or ''}</div>
<h1>🛠 {label}</h1>
{content}
</body></html>"""


def main():
    if len(sys.argv) < 4:
        print("Usage: living_code_agent_wrapper.py <prompt> <next_job_id> [model] [provider] [skills_csv]")
        sys.exit(1)
    
    prompt = sys.argv[1]
    next_job_id = sys.argv[2] if sys.argv[2] != 'None' else None
    model = sys.argv[3] if len(sys.argv) > 3 and sys.argv[3] != 'None' else None
    provider = sys.argv[4] if len(sys.argv) > 4 and sys.argv[4] != 'None' else None
    # Пятый аргумент (необязательный): CSV имён скиллов для предзагрузки,
    # напр. "obsidian,agent-reach". Позволяет агенту сразу уметь ими работать.
    skills_csv = sys.argv[5] if len(sys.argv) > 5 else ''
    skills = [s.strip() for s in skills_csv.split(',') if s.strip()] or None
    
    # Ensure Russian language enforcement
    russian_instruction = "\n\nВажно: Всё общение и отчёты должны вестись исключительно на русском языке. Не используй английский."
    if russian_instruction not in prompt:
        prompt = prompt + russian_instruction
    
    # ═══════════════════════════════════════════════════════════════════════
    # БЕЛЫЙ СПИСОК ПРОТОКОЛА ЖИВОГО КОДА (обновлено 22.10.2026 вечер, приказ
    # владельца: «ставь на кодеров модель glm 5.3, а на проверки и аудит —
    # nemotron 3.5 super VL»): кодеры → z-ai/glm-5.3 (длинная генерация таймаутит
    # 120–150 с на ≥128 ток., но движок держит 1800-с бюджеты на попытку и
    # фолбэк-цепочку), проверки/аудит → nemotron-3.5-super-vl (0.8–8 с,
    # финальный content чистый после reasoning). Локальный llama.cpp запрещён.
    # ═══════════════════════════════════════════════════════════════════════
    DEFAULT_PAIR = ("nvidia/nemotron-3-ultra-550b-a55b", "nvidia")
    model = model or DEFAULT_PAIR[0]
    provider = provider or DEFAULT_PAIR[1]
    if (model, provider) not in ALLOWED_PAIRS:
        print(f"⛔ Пара '{model}' / '{provider}' ЗАПРЕЩЕНА протоколом Живого Кода. "
              f"Разрешены: {sorted(f'{m} ({p})' for m, p in ALLOWED_PAIRS)}. Роль не выполнена.")
        sys.exit(2)

    # Цепочка фолбэков. Порядок: запрошенная пара → остальные модели пула
    # (у каждой своя суточная квота, выжженные пропускаем) → хвост NVIDIA.
    # Локальная пара (space-bunny-free @ opencode-zen) убрана 21.10.2026:
    # HTTP 410 «deprecated» + на этом развёртывании нет ключа opencode-zen
    # (minimax-m3.1-flash-free — «authentication failed»). Самопадение модели
    # в `hermes chat` теперь ловится внутренним фолбэком Hermes на GLM 5.3,
    # поэтому мёртвые пары в цепи только жгут бюджет — их тут быть не должно.
    state = load_budget_state()
    # Предпочтение внутри NVIDIA-хвоста: сначала самые надёжные с полным content.
    _NVIDIA_PREF = {
        "nvidia/nemotron-3-ultra-550b-a55b": 0,
        "nvidia/nemotron-3.5-super-vl-120b-a12b": 1,
        "stepfun-ai/step-5-preview": 1,
        "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning": 2,
        "meta/muse-glimmer-30b": 3,
        "nvidia/nemotron-3.5-lightning-30b-a3b": 4,
        "z-ai/glm-5.3-flash": 5,
        "z-ai/glm-5.3": 6,
    }
    nvidia_pairs = sorted(
        (mp for mp in ALLOWED_PAIRS if mp[1] == "nvidia"),
        key=lambda mp: _NVIDIA_PREF.get(mp[0], 9),
    )

    pool = [p for p in FREE_POOL if not quota_exhausted(state, p[0])]
    dead = [p[0] for p in FREE_POOL if quota_exhausted(state, p[0])]
    want = (model, provider)
    if want in FREE_POOL:
        chain = ([want] if want in pool else []) + [p for p in pool if p != want] + nvidia_pairs
    else:
        chain = pool + nvidia_pairs
    seen = set()
    fallback_chain = [p for p in chain if not (p in seen or seen.add(p))]

    if dead:
        print(f"⚠️  Квота выжжена у: {', '.join(dead)} — иду мимо них до сброса (полночь UTC).")
    if not pool:
        print("⚠️  Весь быстрый пул исчерпан на сегодня — работаю на локальной/NVIDIA.")

    last_error = None
    started_all = time.time()
    print(f"Цепочка: {[m for m, _ in fallback_chain]} | бюджет {CRON_BUDGET}s")
    for attempt, (m, p) in enumerate(fallback_chain, 1):
        elapsed = time.time() - started_all
        remaining = CRON_BUDGET - elapsed
        if remaining < 150:
            print(f"⏳ Бюджет исчерпан ({elapsed:.0f}s из {CRON_BUDGET}s) — останавливаю цепочку, "
                  f"осталось моделей: {len(fallback_chain) - attempt + 1}")
            break
        # Потолок на попытку: зависшая модель не должна съедать весь бюджет —
        # оставляем резерв на фолбэки. Только для бюджетов ≥1800s: у коротких
        # (1200s) резерв РЕЖЕТ реальные прогоны (кодер 20.10 был убит на 1200s).
        reserve = min(900, CRON_BUDGET // 3) if CRON_BUDGET >= 1800 else 0
        agent_timeout = min(agent_timeout_for(p), int(remaining - 60), int(CRON_BUDGET - reserve))
        print(f"Attempt {attempt}/{len(fallback_chain)}: model={m}, provider={p}, timeout={agent_timeout}s")
        result = run_hermes_agent(prompt, model=m, provider=p, timeout=agent_timeout,
                                  skills=skills)
        combined = f"{result.stdout or ''}\n{result.stderr or ''}"

        # 429 → квота ЭТОЙ модели выжжена: помечаем и сразу к следующей, без сна
        if is_quota_error(combined):
            reset_at = mark_quota_exhausted(m, combined)
            print(f"⛔ HTTP 429: квота '{m}' исчерпана. Сброс ~"
                  f"{time.strftime('%H:%M %d.%m', time.localtime(reset_at))} — беру следующую модель.")
            last_error = f"429 rate limit ({m})"
            continue

        if result.returncode == 0:
            print("Success with Hermes!")
            print(result.stdout)
            deliver_role_digest(result.stdout or "", model or "")
            if next_job_id:
                trigger_result = trigger_next_cron_job(next_job_id)
                # Popen отдаёт returncode=None — процесс ещё жив, это НЕ ошибка.
                # Прежний код ждал 0 и печатал «Failed to trigger next job: None»
                # даже при УСПЕШНОМ запуске следующего агента (лог Project1 03:37).
                if trigger_result is None:
                    print("Failed to trigger next job: Popen не вернул процесс")
                else:
                    pid = getattr(trigger_result, "pid", "?")
                    print(f"Triggered next job {next_job_id} (pid {pid}, detached)")
            sys.exit(0)
        else:
            # hermes chat пишет диагностику («Error: Unknown skill(s): …») в
            # STDOUT, а не в stderr. Печатая только stderr, движок маскировал
            # реальную причину пустым «Attempt failed: » и уводил на 8 моделей
            # подряд, ни одна из которых не могла помочь (см. лог Профессора
            # 2026-10-03_04-00-51: все 8 попыток, пустая причина).
            last_error = (result.stderr or result.stdout or "").strip() or "без вывода"
            print(f"Attempt failed: {last_error[-1200:]}")
            if "Unknown skill" in (result.stdout or ""):
                # Конфигурационная ошибка: следующая модель её не исправит.
                print("⛔ Скилл не резолвится — падаю сразу, а не перебираю пул.")
                sys.exit(2)
            time.sleep(2)

    # All attempts failed
    print(f"All fallback attempts failed. Last error: {last_error}")
    # Ψ-FIX 19.10.2026: если забег был реальным (>=600с работы), цепочка
    # ВСЁ РАВНО должна получить управление — частичный цикл идёт на аудит.
    # Конфигурационные сбои (<600s, все тумблеры мертвы) триггер не запускают.
    if next_job_id and (time.time() - started_all) >= 600:
        print(f"[hermes_wrapper] забег реально шёл {time.time() - started_all:.0f}s "
              f"— триггер цепочки сохраняю несмотря на падение пула")
        trigger_next_cron_job(next_job_id)
    # Отчёт о провале тоже должен быть виден: иначе падение слота выглядит
    # как «кодер молчит» (ЛВ-кейсы 22.10 — таймауты пула у Project4).
    _fail_target = os.environ.get("LIVING_CODE_TELEGRAM", "").strip()
    if _fail_target:
        apply_target_env(_fail_target)
        _fail_label = os.environ.get("LIVING_CODE_ROLE", "Роль Живого Кода")
        # Владелец (23.10.2026): отчёты кронов — ТОЛЬКО md-файлами, текст
        # запрещён. Провал тоже уходит документом (tg_send.py → hermes send MEDIA:).
        _fail_md = _write_report_md(
            f"**Статус:** ❌ ПРОВАЛЕН — все модели пула не дали результата\n\n"
            f"**Причина:** {str(last_error or 'без вывода')[-2000:]}\n",
            _fail_label, model or "", failed=True)
        if _fail_md:
            _send_report_file(_fail_md, _fail_target,
                              f"❌ {_fail_label} — слот провален", _fail_label)
        else:
            print("[report] провал-отчёт не записан — доставлять нечего")
    sys.exit(1)


if __name__ == '__main__':
    main()