#!/usr/bin/env python3
"""Клиент универсального сервиса «Agency Hub» на Windows-хосте (totomoto).

Хаб: http://<windows-peer>:8765  (обнаружение: AGENCY_HUB_URL или peer из `tailscale status`).
API:  GET /health · GET /api/tasks · POST /api/tasks · GET /api/results · GET /journal · GET /files/<name>

Режим работы (по расписанию):
  · 09:00–03:00 — приём заданий: локальные очереди (queue/artist|musician) -> POST /api/tasks
  · 03:00–09:00 — обработка на стороне хаба
  · 09:00       — забрать результаты: GET /api/results -> agency/results/ + NIGHTLY-AUDIT -> reports/
"""
import argparse
import ipaddress
import json
import os
import pathlib
import socket
import shutil
import subprocess
import sys
import time
import urllib.request

ORC = pathlib.Path('/home/thomas/LivingCode/orchestration')
STATE = ORC / 'state' / 'agency_hub.json'
RESULTS = pathlib.Path('/home/thomas/LivingCode/agency/results')
REPORTS = pathlib.Path('/home/thomas/LivingCode/reports')
QUEUE_ROOT = pathlib.Path('/home/thomas/LivingCode/queue')
DEFAULT_PORTS = (8765, 3000, 8080)
FROM = 'living-code'


def _in_net(host: str, net) -> bool:
    try:
        return ipaddress.ip_address(host) in net
    except ValueError:
        return False


def discover_hub() -> str:
    # 1) кеш из state: в cron-окружении tailscale может быть вне PATH —
    #    сначала пробуем кешированный URL по /health, скан только при фейле
    try:
        cached = load_state().get('hub')
    except Exception:
        cached = None
    if cached:
        try:
            with urllib.request.urlopen(cached.rstrip('/') + '/health', timeout=3) as r:
                if r.status == 200:
                    return cached.rstrip('/')
        except Exception:
            pass
    env = os.environ.get('AGENCY_HUB_URL')
    if env:
        return env.rstrip('/')
    # ищем windows-peer в tailscale и пробуем порты
    ts = shutil.which('tailscale') or next(
        (p for p in ('/usr/bin/tailscale', '/usr/local/bin/tailscale', '/opt/homebrew/bin/tailscale')
         if os.path.exists(p)), None)
    out = ''
    if ts:
        try:
            out = subprocess.run([ts, 'status'], capture_output=True, text=True, timeout=10).stdout
        except Exception:
            out = ''
    peers = []
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 4 and parts[3] == 'windows':
            peers.append(parts[0])
    # P2 external-audit 28.11 (SSRF/MITM): зондируем только адреса из CGNAT-диапазона
    # Tailscale (100.64.0.0/10) — чужой ввод в `tailscale status` отсекается здесь.
    TS_NET = ipaddress.ip_network('100.64.0.0/10')
    peers = [h for h in peers
             if _in_net(h, TS_NET)]
    for host in peers:
        for port in DEFAULT_PORTS:
            url = f'http://{host}:{port}'
            try:
                with urllib.request.urlopen(url + '/health', timeout=3) as r:
                    if r.status == 200:
                        return url
            except Exception:
                continue
    raise SystemExit('хаб не найден: задай AGENCY_HUB_URL или подними tailscale')


def call(hub, method, path, body=None, timeout=20):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(hub + path, data=data, method=method,
                                 headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read()
    try:
        return json.loads(raw.decode('utf-8'))
    except Exception:
        return raw.decode('utf-8', 'replace')


def load_state():
    if STATE.exists():
        try:
            return json.loads(STATE.read_text(encoding='utf-8'))
        except Exception:
            pass
    return {'hub': None, 'seen': [], 'submitted': []}


def save_state(st):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding='utf-8')


def submit(hub, title, payload, from_=FROM):
    return call(hub, 'POST', '/api/tasks', {'title': title, 'from': from_, 'payload': payload})


def drain_local_queues(hub, st):
    """Все pending-задания из локальных очередей -> в хаб. Возвращает число отправленных."""
    sent = 0
    for kind_dir in ('artist', 'musician'):
        d = QUEUE_ROOT / kind_dir
        if not d.is_dir():
            continue
        for qf in sorted(d.glob('*.json')):
            try:
                q = json.loads(qf.read_text(encoding='utf-8'))
            except Exception:
                continue
            changed = False
            seen_types = set()
            for t in q:
                if t.get('status') != 'pending':
                    continue
                tkey = (kind_dir, qf.stem, t.get('asset_type') or t.get('track_type'))
                if tkey in seen_types:
                    # дубль типа в этой очереди — откладываем, шлём один
                    t['status'] = 'deferred'
                    changed = True
                    continue
                seen_types.add(tkey)
                key = f'{kind_dir}:{qf.stem}:{json.dumps(t, sort_keys=True, ensure_ascii=False)}'
                if key in st['submitted']:
                    continue
                title = f"{kind_dir}: {t.get('asset_type') or t.get('track_type') or 'gen'} ({qf.stem})"
                payload = {'kind': kind_dir, 'project': t.get('project', qf.stem), 'task': t}
                try:
                    r = submit(hub, title, payload)
                    tid = r.get('id') if isinstance(r, dict) else None
                    print(f'[submit] {title} -> id={tid}')
                    st['submitted'].append(key)
                    t['status'] = 'submitted'
                    t['hub_task_id'] = tid
                    t['submitted_at'] = time.strftime('%Y-%m-%dT%H:%M:%S')
                    changed = True
                    sent += 1
                except Exception as e:
                    print(f'[submit] ОШИБКА {title}: {e}')
            if changed:
                qf.write_text(json.dumps(q, ensure_ascii=False, indent=1), encoding='utf-8')
    return sent


def collect(hub, st):
    """Скачать новые результаты хаба в agency/results/ и аудиты в reports/."""
    RESULTS.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)
    data = call(hub, 'GET', '/api/results')
    results = data.get('results', []) if isinstance(data, dict) else []
    new = 0
    for r in results:
        name = r.get('name') or ''
        if not name or name in st['seen']:
            continue
        url = r.get('url') or f'/files/{name}'
        dest = RESULTS / name
        try:
            with urllib.request.urlopen(hub + url, timeout=60) as resp:
                dest.write_bytes(resp.read())
            st['seen'].append(name)
            new += 1
            print(f"[collect] {name} ({dest.stat().st_size} байт) — {r.get('title','')[:60]} [{r.get('note','')}]")
            if 'AUDIT' in name.upper() and name.upper().endswith('.MD'):
                (REPORTS / name).write_bytes(dest.read_bytes())
                print(f'[collect] аудит -> reports/{name}')
        except Exception as e:
            print(f'[collect] ОШИБКА {name}: {e}')
    return new


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['status', 'submit', 'drain', 'collect', 'journal', 'discover'])
    ap.add_argument('--title', default='')
    ap.add_argument('--payload', default='{}')
    args = ap.parse_args()

    try:
        hub = discover_hub()
    except SystemExit as e:
        # Хаб недоступен (Windows-хост офлайн): drain/collect тихо пропускают
        # такт — локальная очередь сохраняется, catch-up произойдёт позже.
        # Диагностические команды (status/discover/journal) всё ещё падают громко.
        if args.cmd in ('drain', 'collect'):
            print(f'[skip] {e}', file=sys.stderr)
            sys.exit(0)
        raise
    st = load_state()
    st['hub'] = hub

    if args.cmd == 'discover':
        print(hub)
    elif args.cmd == 'status':
        h = call(hub, 'GET', '/health')
        t = call(hub, 'GET', '/api/tasks')
        r = call(hub, 'GET', '/api/results')
        print(f'hub: {hub}')
        print(f'health: {h}')
        tasks = t.get('tasks', []) if isinstance(t, dict) else []
        by_status = {}
        for x in tasks:
            by_status[x.get('status', '?')] = by_status.get(x.get('status', '?'), 0) + 1
        print(f'tasks: {len(tasks)} {by_status}')
        files = r.get('files', []) if isinstance(r, dict) else []
        print(f'outbox files: {len(files)}; results: {len(r.get("results", []))}')
        print(f'local seen: {len(st["seen"])}, submitted: {len(st["submitted"])}')
    elif args.cmd == 'submit':
        payload = json.loads(args.payload)
        r = submit(hub, args.title or 'task', payload)
        print(json.dumps(r, ensure_ascii=False))
        if isinstance(r, dict) and r.get('id'):
            st['submitted'].append(r['id'])
    elif args.cmd == 'drain':
        n = drain_local_queues(hub, st)
        print(f'отправлено в хаб: {n}')
    elif args.cmd == 'collect':
        n = collect(hub, st)
        print(f'новых результатов: {n}')
    elif args.cmd == 'journal':
        print(call(hub, 'GET', '/journal'))
    save_state(st)


if __name__ == '__main__':
    main()
