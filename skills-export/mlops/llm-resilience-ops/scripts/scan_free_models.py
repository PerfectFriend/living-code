#!/usr/bin/env python3
"""Scan configured LLM providers for FREE models, benchmark availability+latency.
Keys are read from env/auth.json and NEVER printed. Results -> scratch JSON + table."""
import json, os, re, sys, time, threading, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor

HOME = os.path.expanduser('~')
OUT = os.path.join(HOME, '.hermes/cache/scratch/free_models_scan.json')
os.makedirs(os.path.dirname(OUT), exist_ok=True)

DEFAULT_BASES = {
    'nvidia': 'https://integrate.api.nvidia.com/v1',
    'openrouter': 'https://api.openrouter.ai/api/v1',
    'nous': 'https://inference-api.nousresearch.com/v1',
    'opencode-zen': 'https://opencode.ai/zen/v1',
    'openai-api': 'https://api.openai.com/v1',
    'anthropic': 'https://api.anthropic.com/v1',
}
ENV_CUSTOMS = [
    ('orcarouter', 'https://api.orcarouter.ai/v1', 'ORCAROUTER_API_KEY'),
    ('apinex', 'https://api.apinex.bond/v1', 'APINEX_API_KEY'),
    ('codecraft', 'https://codecraftapi.com/v1', 'CODECRAFT_API_KEY'),
    ('kiosapi', 'https://kiosapi.com/v1', 'KIOSAPI_API_KEY'),
    ('apmix', 'https://api.apmix.ai/v1', 'HERMES_CUSTOM_APMIX_API_KEY'),
]
# Substrings banned by owner policy — exclude from results even if free/fast.
BANNED_SUBSTRINGS = ('nemotron',)

def load_providers():
    provs = {}  # name -> {base, key}
    try:
        auth = json.load(open(os.path.join(HOME, '.hermes/auth.json')))
    except Exception:
        auth = {}
    pool = auth.get('credential_pool', {})
    for k, v in pool.items():
        entries = v if isinstance(v, list) else [v]
        for ent in entries:
            if not isinstance(ent, dict):
                continue
            name = re.match(r'([^\[]+)', k).group(1)
            base = ent.get('base_url') or DEFAULT_BASES.get(name)
            key = ent.get('api_key') or ent.get('access_token') or ent.get('agent_key')
            if name == 'anthropic':
                continue  # нужен особый заголовок; платный
            if base and key and name not in provs:
                provs[name] = {'base': base.rstrip('/'), 'key': key}
            elif base and not key and name in ('nvidia',):
                envk = os.environ.get('NVIDIA_API_KEY')
                if envk:
                    provs.setdefault(name, {'base': base.rstrip('/'), 'key': envk})
    for name, base, envk in ENV_CUSTOMS:
        key = os.environ.get(envk)
        if key and name not in provs:
            provs[name] = {'base': base.rstrip('/'), 'key': key}
    return provs

def http_json(url, key, method='GET', payload=None, timeout=20, extra_headers=None):
    h = {'Authorization': f'Bearer {key}'}
    if extra_headers:
        h.update(extra_headers)
    data = None
    if payload is not None:
        data = json.dumps(payload).encode()
        h['Content-Type'] = 'application/json'
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, json.loads(r.read().decode())

def is_free(m):
    mid = str(m.get('id', ''))
    if ':free' in mid or 'free' in mid.lower():
        return True
    pr = m.get('pricing')
    if isinstance(pr, dict):
        vals = [pr.get('prompt'), pr.get('completion'), pr.get('request')]
        try:
            if all(float(v) == 0 for v in vals if v is not None) and vals:
                return True
        except (TypeError, ValueError):
            pass
    return False

def list_models(pname, base, key):
    """Return list of (model_id, free_bool)."""
    try:
        st, d = http_json(base + '/models', key, timeout=25)
    except urllib.error.HTTPError as e:
        if e.code == 403:  # некоторые агрегаторы принимают x-api-key
            try:
                st, d = http_json(base + '/models', key, timeout=25,
                                  extra_headers={'x-api-key': key})
            except Exception as e2:
                return None, f'models-list error: HTTP {e.code} / x-api-key: {e2}'
        else:
            return None, f'models-list error: {e}'
    except Exception as e:
        return None, f'models-list error: {e}'
    models = d.get('data') if isinstance(d, dict) else d
    if not isinstance(models, list):
        return None, f'unexpected /models shape: {str(d)[:120]}'
    out = []
    for m in models:
        mid = m.get('id') if isinstance(m, dict) else str(m)
        if mid:
            out.append((mid, is_free(m) if isinstance(m, dict) else ':free' in mid))
    return out, None

def bench(pname, base, key, model, sem):
    payload = {
        'model': model,
        'messages': [{'role': 'user', 'content': 'Reply with exactly: OK'}],
        'max_tokens': 5, 'temperature': 0,
    }
    with sem:
        t0 = time.time()
        try:
            st, d = http_json(base + '/chat/completions', key, method='POST',
                              payload=payload, timeout=45)
            dt = time.time() - t0
            usage = d.get('usage', {}) or {}
            comp = usage.get('completion_tokens', 0)
            return {'provider': pname, 'model': model, 'ok': True, 'ms': round(dt * 1000),
                    'status': st, 'completion_tokens': comp,
                    'tps': round(comp / dt, 1) if dt > 0 else None, 'error': None}
        except urllib.error.HTTPError as e:
            body = ''
            try:
                body = e.read().decode()[:200]
            except Exception:
                pass
            return {'provider': pname, 'model': model, 'ok': False, 'ms': round((time.time() - t0) * 1000),
                    'status': e.code, 'completion_tokens': 0, 'tps': None,
                    'error': f'HTTP {e.code}: {body}'}
        except Exception as e:
            return {'provider': pname, 'model': model, 'ok': False, 'ms': round((time.time() - t0) * 1000),
                    'status': None, 'completion_tokens': 0, 'tps': None, 'error': str(e)[:200]}

def main():
    provs = load_providers()
    print(f'Провайдеров с ключами: {len(provs)}: {", ".join(sorted(provs))}\n')
    all_models = {}
    for pname, p in provs.items():
        models, err = list_models(pname, p['base'], p['key'])
        if err:
            print(f'[{pname}] {err}')
            continue
        free = [m for m, f in models if f]
        print(f'[{pname}] всего моделей: {len(models)}, free-flagged: {len(free)}')
        all_models[pname] = {'base': p['base'], 'models': models, 'free': free}

    # Кандидаты: free-flagged; если флагов нет — первые 25 (напр. NIM free-tier), cap 40 на провайдера
    candidates = []
    for pname, info in all_models.items():
        chosen = info['free'] if info['free'] else [m for m, _ in info['models']][:25]
        for m in chosen[:40]:
            if not any(b in m.lower() for b in BANNED_SUBSTRINGS):
                candidates.append((pname, m))
    print(f'\nК тесту кандидатов: {len(candidates)} (бан-фильтр уже применён)\n')

    sem = threading.Semaphore(6)
    results = []
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(bench, pname, provs[pname]['base'], provs[pname]['key'], model, sem)
                for pname, model in candidates]
        for f in futs:
            r = f.result()
            results.append(r)
            mark = 'OK ' if r['ok'] else 'ERR'
            print(f'{mark} {r["provider"]:14s} {r["model"][:60]:60s} {r["ms"]:6d} ms  {r["error"] or ""}')

    results.sort(key=lambda r: (not r['ok'], r['ms']))
    json.dump({'scanned_at': time.strftime('%Y-%m-%dT%H:%M:%S%z'),
               'providers': {k: {'base': v['base'], 'n_models': len(v['models']), 'free': v['free']}
                             for k, v in all_models.items()},
               'results': results}, open(OUT, 'w'), ensure_ascii=False, indent=1)
    print(f'\nСохранено: {OUT}')
    ok = [r for r in results if r['ok']]
    print(f'\n=== FREE и доступные, от быстрейшей к медленной ({len(ok)}/{len(results)}) ===')
    print(f'{"#":>2} {"ms":>7} {"t/s":>6}  {"provider":14s} model')
    for i, r in enumerate(ok, 1):
        print(f'{i:>2} {r["ms"]:>7} {str(r["tps"]):>6}  {r["provider"]:14s} {r["model"]}')

if __name__ == '__main__':
    main()
