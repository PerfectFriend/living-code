# Product priorities (set by the owner 2026-09-27)

## Order of work

1. **Dashboard** — React/Vite frontend, `superguard-dashboard/`
2. **Telegram bot** — `superguard-api/app/services/telegram_bot.py`
3. **Desktop app with tray monitor** — `superguard-api/app/services/tray_monitor.py`,
   `tray_icons.py`, `security_status.py`

Everything else waits behind these three.

## Notification channels are NOT optional

Email, Signal and WhatsApp must all eventually be implemented as notifier
types. The owner was explicit: "нотификации по разным каналам они не лишние -
их все надо будет реализовать". Do not propose cutting them to save time, and
do not treat an unimplemented channel as dead code to delete.

They are deferred, not cancelled: while only Telegram has a real delivery
path, the other types are shown in the menu labelled "not implemented"
(clicking explains why) rather than offering a Test button that cannot work.
`app/services/notifier_fields.py` already carries the field list for every
type, so enabling one is adding a delivery path, not designing a flow.

## The four tray states

The tray icon is the always-visible surface, so it is the strictest one:

- ⬜ grey — starting. The install is loading, configuring equipment, arming
  sites. Reports nothing as covered, because nothing has been checked yet.
- 🟢 green — ok. Equipment reachable, sites armed, no alarms.
- 🟡 yellow — degraded. Equipment fault or a site not armed, with the
  offending device named.
- 🔴 red — alarm. One or more triggered alarms.

Precedence is ALARM > DEGRADED > OK, and it is not arbitrary: tampering trips
the detector *and* takes the camera offline, so reporting that as degraded
would bury the one thing the operator must see. STARTING sits below ALARM for
the same reason — a real alarm during startup still has to be announced.

## Tray responsibilities beyond the icon

- Opens the main window on request.
- Round-robin polling: one device per tick, actuators then cameras, each
  actuator pinged and each camera asked for a control frame. One device per
  tick so a hang cannot stall the cycle.
- Notifies on a state *change*, never on every poll — a tray that speaks every
  15 seconds while degraded gets dismissed, which is the failure a status icon
  exists to prevent.
- Only *entering* grey is silent. Leaving it for yellow or red is the first
  real fault and must speak up.

## Known gap: arming is not modelled

There is no `is_armed` column on Site. "Все сайты на охране" cannot be
reported truthfully until arming exists as state. Until then
`/system/health` treats every active site as armed, and
`TrayMonitor.set_unarmed_sites()` is the seam where real arming will land.
Do not present a green icon as "all sites armed" before that column exists.
