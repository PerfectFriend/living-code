# i18n Translation Updates — SuperGuard Dashboard (2026-08-20)

## New Namespace: `sidebar`
Added to all 3 locales (RU, EN, ES) for sidebar navigation items:
```json
"sidebar": {
  "dashboard": "Дашборд / Dashboard / Panel",
  "oxrana": "ОХРАНА / Security / Seguridad",
  "sites": "Объекты / Sites / Sitios",
  "cameras": "Камеры / Cameras / Cámaras",
  "detectors": "Детекторы / Detectors / Detectores",
  "actuators": "Исполнители / Actuators / Actuadores",
  "alarms": "Тревоги / Alarms / Alarmas",
  "notifiers": "Уведомители / Notifiers / Notificadores",
  "system": "Система / System / Sistema"
}
```

## Expanded Namespaces

### `notifiers` — 7 Notification Types
Full configuration UI translations for:
- **telegram**: botToken, chatId, parseMode, telegramHelp
- **email**: smtpHost, smtpPort, smtpUser, smtpPass, fromEmail, toEmails
- **webhook**: webhookUrl, method, headers, timeout
- **mqtt**: broker, topic, username, password, clientId
- **pushover**: userKey, apiToken, device
- **signal**: phoneNumber, apiUrl
- **sms**: provider, accountSid, authToken, fromNumber, toNumber

Plus trigger settings: notifyOnTrigger, notifyOnAck, notifyOnResolve
Actions: testSuccess, testFailed, createFirstNotifier, editNotifier
Telegram bot commands reference: cmdStart through cmdHelp

### `sites` — Enhanced Site Management
Added fields: timezone, latitude, longitude, isActive, actuators, detectors, activeAlarms
Placeholders: siteNamePlaceholder, descriptionPlaceholder, notSet
Actions: confirmDelete, noSites, editSite, editSiteDescription, addSiteDescription, saving

### `detectors` — Full Detector Config
Fields: modelPath, confidenceThreshold, iouThreshold, requireFrames, autoResolveFrames, classes
Placeholders: detectorNamePlaceholder, descriptionPlaceholder, selectType
Actions: testSuccess, confirmDelete, noDetectors, editDetector, editDetectorDescription, addDetectorDescription, saving

### `actuators` — Full Actuator Config
Config fields per type (Tuya: ip, device_id, local_key, mac, port, version)
Status: online, offline, on, off, turnOn, turnOff, lastStatus, lastPower, lastSeen
Actions: commandSent, confirmDelete, noActuators, editActuator, editActuatorDescription, addActuatorDescription, saving

### `alarms` — Alarm Acknowledge Flow
acknowledgeAlarm, acknowledgeDescription, note, notePlaceholder, acknowledging
refresh, errorLoading, retry, noAlarms
States: triggered, acknowledged, resolved, silenced

---

## File Structure
```
src/locales/
├── ru.json   — 501 lines (was 418)
├── en.json   — 485 lines (was 418) 
└── es.json   — 485 lines (was 418)
```

All namespaces: common, sidebar, dashboard, oxrana, sites, cameras, detectors, actuators, alarms, notifiers, system

---

## Sidebar Integration
```typescript
// src/components/layout/Sidebar.tsx
import { useTranslation } from 'react-i18next';
const { t } = useTranslation('sidebar');
// menuItems now use t('dashboard'), t('oxrana'), etc.
```

---

## Usage Pattern in Components
```typescript
const { t } = useTranslation('notifiers');
// t('typeTelegram') → "Telegram" / "Телеграм" / "Telegram"
```

---

## Verification
```bash
pnpm build  # All i18n keys resolve, no missing translation errors
```