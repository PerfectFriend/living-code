# Структурная сессия 2026-08-26: PXNode → ParanoidStack/node + P6 hardening

## Уточнение идентичности репозиториев (ВАЖНО, от владельца)

- `~/ParanoidX` = **Пикси Нода** = LIVE production relay. Permanent ban. Код там не трогаем, обновляем только бинарь через деплой-цепочку.
- `~/XAudit/PXNode` = dev-репо (рабочая копия). Раньше назывался "каноническим" — это НЕ точность, а копия с историей разработки. Будет заархивирован после миграции.
- `~/XAudit/ParanoidStack` = android монорепо (sdk/, store/, keyboard-ime/, guard/, island/, android/, transport/). Сюда имплантируется Go-код node как `ParanoidStack/node/`.

## Директивы владельца в этой сессии

1. "всё что ты делаешь тут — коммитишь в ParanoidStack" — новая работа идёт в монорепо.
2. "надо PXNode как-то имплантировать в стек, а оригинальную папку убрать в архив" — `/home/thomas/XAudit/PXNode` → `_archive/PXNode-pre-stack-migration/` после успешной миграции.
3. "главное Пикси Ноде в Курилке сказать куда переехало её добро" — append-only пост в `/home/thomas/Documents/ObsidianVault/KURILKA.md` (диалект МАТРИЦА, подпись `## [дата] Пикси Нода`).
4. "не поломать ничего чтобы нода не упала" — проверить все hardcoded пути ДО мува.
5. "в гитхаб пока ничего не надо коммитить, всё только в локальный гит на флешке" — origin: `usb /run/media/thomas/1c23f291-16dd-4af8-a9a9-0460511e75dd/git/ParanoidStack.git` (создан `git init --bare`).

## Хардкод-пути, найденные в PXNode (для миграционного fixes)

**Безопасно (runtime data, live-tree):**
- `~/ParanoidX` — production, НЕ ТРОГАТЬ
- `~/.local/share/ParanoidX/` — data_dir + onion-ключи, НЕ ТРОГАТЬ

**Требуют env-var при муве:**
- `internal/api/paranoidx_vless.go:115,158,300`, `paranoidx_vmess.go:117,161,262`, `internal/protocols/registry.go:103` — `os.Getenv("HOME")+"/ParanoidX/scripts/…"` → заменить на `PXNODE_SCRIPTS_DIR` env var с fallback на текущий путь
- `cmd/ParanoidX/main.go:141` — `~/.local/share/ParanoidX` — ОК (runtime)
- `internal/api/wizard.go:31`, `system_status.go:53`, `admin.go:135` — `os.ExpandEnv("$HOME/.local/share/ParanoidX")` — ОК (runtime)
- `internal/api/bridge_chain.go` — много `$HOME/.local/share/ParanoidX/...` — ОК (runtime, chain.json, tor config)

**CI (`.github/workflows/ci-cd.yml`)** — надо проверить при пуше в GitHub позже.

## P6 hardening — закрытые таски (4 коммита в XAudit/PXNode→usb)

| Коммит | Что | Тесты |
|---|---|---|
| `2777fb6` | `internal/common/exec.go`: `ExecWithTimeout` + `ExecCmdCtx` (deadline hard) | `internal/common/exec_test.go` — kill-on-timeout, cancel-kills |
| `19c5c5b` | appstore `extractArchive`: anti-tarbomb (abs paths, `..`, symlinks, hardlinks), mode mask `& 0777` | `internal/appstore/extract_test.go` — traversal/absolute/symlink reject |
| `94c638a` | appstore HTTP: `RateLimiter(1 tok/min, burst 3, per-IP)` на install/uninstall/start/stop + wiring в `main.go` | `handlers_limit_test.go` — nil/allow/deny limiter |
| `3f2ffd6` | appstore `ProcessManager`: crash-loop guard backoff 5s→5m (cap 5 attempts), `ResetRestartAttempts` escape hatch, `AutoRestart` флаг | `process_manager_restart_test.go` — backoff math + reset semantics |

## Новые паттерны (вошли в код)

### 1. Anti-tarbomb tar-распаковщик
```go
// Все правила разом:
if name == "" || strings.HasPrefix(name, "/") || filepath.IsAbs(name) → reject
cleaned := filepath.Clean(name);  if cleaned != name || strings.HasPrefix(cleaned, "..") → reject
switch header.Typeflag { case tar.TypeDir, tar.TypeReg: OK; default: reject } // symlink/hardlink 403
destAbs, _ := filepath.Abs(destDir)
if !strings.HasPrefix(targetPath, destAbs+sep) && targetPath != destAbs → reject
os.Chmod(targetPath, os.FileMode(header.Mode)&0777) // mask setuid/sticky
```

### 2. Crash-loop guard (ProcessManager)
```go
initialRestartBackoff = 5s;  maxRestartBackoff = 5m;  maxRestartAttempts = 5
delay := initialRestartBackoff << uint(attempts-1)  // 5,10,20,40,80, cap 5min
if attempts > maxRestartAttempts → log "giving up until manual reset", return
// После scheduleRestart: проверить IsRunning + status==Error + GetApp не nil, потом StartProcess
// ResetRestartAttempts удаляет обе map-записи — вызывать из StopApp/StartApp
```

### 3. Per-IP rate limiter на state transitions
```go
installLimiter := middleware.NewRateLimiter(1, 3, time.Minute) // rate, burst, interval
handler.SetInstallRateLimiter(l)  // interface{Allow(ip string) bool}
// checkInstallLimit: SplitHostPort(RemoteAddr), Allow(ip) → 429
```

## Фаза P7-P9 (отложены, из EVOLUTION-PLAN-V4)
- P7: android-sdk/transport-sdk инвентаризация + AAR (вопрос: коммитить в PXNode или ParanoidStack?)
- P8: покрыть тестами 7 no-test пакетов (cmd/ParanoidX, px-tunnel, px-vault, cryptocloud, paranoidx, transport, transport/turn)
- P9: PXStoreExchange v1.1 — гостевые APK на ноду с подписью кузницы

## Git на флешке (usb)
- `ParanoidX.git` — уже был, 90 коммитов, push OK
- `ParanoidStack.git` — создан в сессии (`git init --bare`), ждёт первого push после миграции

## Правило для будущих сессий
При миграции в `ParanoidStack/node/` — сначала grep `os.Getenv("HOME")+"/ParanoidX"` по всему internal/, заменить на `PXNODE_SCRIPTS_DIR` env var с fallback. Тесты зелёные, потом push на usb.
