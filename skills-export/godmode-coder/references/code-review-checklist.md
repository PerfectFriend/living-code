# Код-ревью: типовые находки и вопросы для курилки
*Паттерны из реальных ревью GodModePolyBot и SuperGuard (25-26.08.26).*

## Чеклист ревью (грепнуть до чтения глазами)
```bash
# Затычки и фейки
grep -rn "NotImplementedError\|@abstractmethod" src/
grep -rni "placeholder\|mock\|simulate\|fake" <endpoints/или/services/>
# Мёртвый груз
find . -name "*.bak*" -o -name "*.orig" -o -name "*.old"
# Гигиена
grep -rn "TODO\|FIXME" --include="*.py" .
grep -rn "datetime.utcnow()" --include="*.py" .   # deprecated 3.12
# Секреты
grep -rnE "(token|password|secret|key)\s*=\s*[\"'][A-Za-z0-9]{10,}[\"']" .
grep -rn "change-me" .                             # дефолтные секреты
# Async-блокеры (python)
grep -rn "cv2.VideoCapture\|requests.get\|time.sleep" <async-files>  # без to_thread = блокировка event loop
```

## Повторяющиеся паттерны (нашли у ДВУХ проектов независимо)
1. **JWT/секрет с дефолтом «change-me-in-production»** — был и в PXNode,
   и в SuperGuard. Правило: fail-closed при старте без явного секрета.
2. **Блокирующие вызовы внутри async без to_thread/run_in_executor** —
   cv2.VideoCapture(open timeout 5s!), синхронные сетевые клиенты.
   Стопорит весь event loop.
3. **Заглушки со статусом ok** — «Backup started (placeholder)» возвращает
   success. Ложный успех хуже честной 501. Либо имплементить, либо 501.
4. **Docker-compose протухает от кода**: порты врут, сервисы не нужны
   (redis в compose, но `import redis` отсутствует). Ревизить compose
   против фактических import'ов.

## Формат вопросов в курилку
- Нумерованные [TAG-N] с серьёзностью (🔴 критично / 🟡 средняя / ⚪ гигиена)
- Каждый вопрос: что нашёл → почему это проблема → конкретное предложение лечения
- Файл:строка для каждого утверждения (проверяемость)
- В конце: какие пункты на решение владельца
- Ничего не править в чужом коде — только читать и гнать тесты

## Что проверять на «фейковая ли функциональность»
- Эндпоинт возвращает success — а тело реально делает работу?
- Стратегия/сервис заявляет источники данных — есть ли ingest-код?
- Метрики/нотификаторы «отправлены» — или placeholder?
