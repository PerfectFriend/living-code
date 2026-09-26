# Code Audit Report — Template

Copy this skeleton, fill per finding with `file:line`, PoC, and fix.

---

# Глубокий аудит кода <PROJECT>

**Дата:** YYYY-MM-DD
**Репозиторий:** `<owner>/<repo>` (private/public)
**Коммит:** `<sha>`
**Аудитор:** Hermes Agent
**Среда:** Linux, Go X.Y.Z

---

## 1. Резюме

| Метрика | Значение |
|----------|----------|
| Go-пакетов | N |
| `go build ./...` | ❌/✅ (+ note) |
| `go vet ./...` | ✅/❌ |
| `go test ./...` | ❌: N FAIL in <pkg> |
| Critical | N |
| High | N |
| Medium | N |

**Вердикт:** <одна строка>

---

## 2. Critical уязвимости

### 🔴 C1 — <title>
**Файл:** `path:line`
**Эндпоинт:** `METHOD /api/...`
<описание + эксплоит-кусок>
**Исправление:** <конкретно>

---

## 3. High уязвимости
### 🟠 H1 — ...

---

## 4. Medium уязвимости
### 🟡 M1 — ...

---

## 5. Build & Test
<команды + вывод>

---

## 6. Позитивные моменты
✅ ...

---

## 7. План исправлений (приоритет)
| # | Приоритет | Действие | Файл |
|---|-----------|----------|------|
| 1 | 🔴 CRIT | ... | ... |

---

## 8. Команды верификации
```bash
export PATH=$PATH:/usr/local/go/bin
cd <repo>
go build ./...
go test ./internal/<pkg>/...
go vet ./...
```
