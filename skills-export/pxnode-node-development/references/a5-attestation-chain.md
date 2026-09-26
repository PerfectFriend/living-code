# A5: Attestation Chain — реализация (2026-08-24)

## Что сделано
- `internal/audit/heartbeat.go` — HeartbeatLoop(5min), heartbeat() пишет JSON snapshot в журнал
- Каждый heartbeat сопровождается записью `kind=sig` с Ed25519-подписью `{seq}|{time}|{kind}|{hash}`
- `audit.Server.VerifyHeartbeats()` → метрики для `/api/audit/verify` (chain_ok, heartbeat_n, sig_n, last_heartbeat_time)
- `Journal.SetMaxAge(30*24h)` + `trimLocked()` — кольцевая ротация (не затирает последний PrevHash линию)
- Журнал: `~/.local/share/ParanoidX/audit/audit_journal.jsonl`, pub: `audit_pub.ed25519`

## Endpoints
- `/api/audit/pubkey` → hex Ed25519 pub
- `/api/audit/identity` → подписанный snapshot
- `/api/audit/journal?limit=N` → последние записи + verify_error
- `/api/audit/verify` → одностраничный отчёт (chain + свежесть heartbeat)
- `/api/audit/challenge` → nonce+ts+sig liveness proof

## Главный файл инициализации
`cmd/ParanoidX/main.go` — после старта api:
```go
if auditSrv != nil { go auditSrv.HeartbeatLoop(nil) }
```
(передаём nil → heartbeat сам опрашивает :8000/api/system/status через `collectStatus`)

## Тест
```bash
go build ./... && go vet ./internal/audit/ && go test ./internal/audit/ -count=1
curl -s localhost:8000/api/audit/verify | jq .chain_ok   # expect true
```

## Pitfalls
- Journal file — JSONL; `splitNonEmpty` возвращает `[]byte`, каст в string при сборе keep-списка.
- `trimLocked`: trim только если мусор ≥50% файла (защита от постоянного IO).
- canonicalTime формат: `2006-01-02T15:04:05.000000Z07:00` (миллисекунды+Z).
- Ed25519 ключ НЕ ротируется автоматически (по правилу проекта) — лежит под 0600 в dataDir/audit/.

## A6 Challenger
`tools/px-auditor` — Python-скрипт: challenge → verify sig через PyNaCl → fetch /verify →
проверка chain_integrity + heartbeat_fresh (< 11 минут). Exit 0/1 для systemd watchdog.
