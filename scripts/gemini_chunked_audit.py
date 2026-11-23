#!/usr/bin/env python3
"""Покрывающий аудит через Gemini: код режется на чанки, каждый — отдельный чат.
Причина: веб-Gemini читает прикреплённый .txt только частично (~19 файлов),
и не умеет ходить на GitHub. Чанки по ~110 КБ читаются целиком.
"""
import json, os, subprocess, time, pathlib

SRC = pathlib.Path('/home/thomas/LivingCode/orchestration')
OUT = pathlib.Path('/home/thomas/.hermes/cache/scratch/audit')
BUNDLE = OUT / 'livingcode-bundle.txt'
CHUNKS = OUT / 'chunks'
CHUNKS.mkdir(parents=True, exist_ok=True)
env = dict(os.environ); env['PATH'] = os.path.expanduser('~/build/npm-global/bin') + ':' + env['PATH']
S = ['agent-browser', '--session', 'audit']
PROMPT_FILE = SRC / 'prompts/cloud_audit_prompt.md'


def run(args, t=120):
    return subprocess.run(S + args, capture_output=True, text=True, env=env, timeout=t)


def js(expr, t=60):
    r = run(['eval', expr], t); v = r.stdout.strip()
    try:
        return json.loads(v) if v.startswith('"') else v
    except Exception:
        return v


def build_chunks(max_chars=115000):
    """Режем бандл по маркерам '===== FILE:'."""
    text = BUNDLE.read_text(encoding='utf-8')
    parts, cur = [], []
    for block in text.split('\n\n===== FILE: ')[1:]:
        b = '\n\n===== FILE: ' + block
        if sum(len(x) for x in cur) + len(b) > max_chars and cur:
            parts.append(cur); cur = []
        cur.append(b)
    if cur:
        parts.append(cur)
    files = []
    for i, group in enumerate(parts, 1):
        p = CHUNKS / f'chunk_{i:02d}.txt'
        p.write_text(''.join(group), encoding='utf-8')
        names = [g.split(' ', 1)[0].split(' (')[0] for g in group]
        files.append({'n': i, 'path': str(p), 'bytes': p.stat().st_size,
                      'count': len(group), 'names': names})
    return files


def audit_chunk(meta):
    n = meta['n']
    run(['open', 'https://gemini.google.com/app'], 120); time.sleep(9)
    run(['upload', 'input[type=file]', meta['path']], 180); time.sleep(7)
    listed = '\n'.join('  - ' + x for x in meta['names'][:40])
    prompt = (
        f"Это часть {n} аудита протокола «Живой Код». Прикреплён текстовый бандл — "
        f"{meta['count']} файлов, {meta['bytes']//1024} КБ. Между файлами маркеры '===== FILE: путь ====='.\n"
        f"Файлы этой части:\n{listed}\n\n"
        "Аудитируй ИМЕННО эти файлы (читай их содержимое в приложении). "
        "Номера строк проверяй по приложенному тексту — не выдумывай.\n\n"
        + PROMPT_FILE.read_text(encoding='utf-8')
        + f"\n\nПОСЛЕДНИЙ БЛОК ОТВЕТА (это часть {n}, её конец):\n"
          "## Итог части\n"
          f"5–7 самых важных дефектов этой части с severity и ссылкой на проверенную строку, "
          f"и один абзац: что в этой части чинить первым."
    )
    run(['fill', 'div.ql-editor[contenteditable="true"]', prompt], 180); time.sleep(2)
    run(['press', 'Enter'], 60); time.sleep(12)
    url = js('location.href')
    last, stable, deadline = '', 0, time.time() + 600
    while time.time() < deadline:
        body = js("(document.body.innerText||'')") or ''
        gen = bool(js("!!document.querySelector('button[aria-label*=\"стоп\" i],button[aria-label*=\"stop\" i]')"))
        resp = js("(()=>{const e=document.querySelector('model-response');return e?e.innerText:''})()") or ''
        print(f"[chunk {n}] gen={gen} len={len(resp)}", flush=True)
        if resp and resp == last:
            stable += 1
            if stable >= 3:
                break
        else:
            stable = 0
        last = resp
        time.sleep(15)
    resp = js("(()=>{const e=document.querySelector('model-response');return e?e.innerText:''})()") or ''
    f = OUT / f'gemini_chunk_{n:02d}.md'
    f.write_text(f'# Gemini audit — часть {n}/{meta["count"]} файлов\n# chat: {url}\n\n' + resp, encoding='utf-8')
    print(f'[chunk {n}] сохранено {len(resp)} символов -> {f}', flush=True)
    return len(resp)


if __name__ == '__main__':
    chunks = build_chunks()
    print('чанков:', len(chunks), [(c['n'], c['count'], c['bytes'] // 1024) for c in chunks], flush=True)
    for c in chunks:
        if (OUT / f'gemini_chunk_{c["n"]:02d}.md').exists():
            print(f"[chunk {c['n']}] уже сохранён — пропускаю", flush=True)
            continue
        try:
            audit_chunk(c)
        except Exception as e:
            print(f"[chunk {c['n']}] ОШИБКА: {type(e).__name__}: {e}", flush=True)
    print('ГОТОВО', flush=True)
