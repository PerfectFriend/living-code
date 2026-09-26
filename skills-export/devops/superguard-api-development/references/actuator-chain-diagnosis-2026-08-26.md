# Actuator (lamp) chain — diagnosis & wiring map (2026-08-26)

Why «red car doesn't turn on the lamps» — findings from tracing the full
alarm → actuator path. Read together with `alarm-protocol.md`.

## How the chain is wired (current state)
1. `_trigger_alarm()` calls `await self._control_actuators(camera.id, True)` (detection_engine.py ~line 960).
2. `_control_actuators` looks up `self._actuator_bindings[camera_id]` — a dict of camera_id → **actuator NAME strings** (not ids!), loaded by `_load_actuator_bindings()` from the `actuator_bindings` table.
3. For each name it re-queries `Actuator WHERE name = <name> AND is_enabled == True`, then:
   - broadcasts WS `actuator.command` to the site, AND
   - calls `actuator_engine.queue_command(actuator.id, "on"/"off")` via `app.state.actuator_engine`.
4. ActuatorEngine loads Tuya devices at startup (`Loaded actuator: Свет (ActuatorType.tuya)`) and executes queued commands through tinytuya (device config lives in `actuators.config` JSON: mac/ip/device_id/local_key, v3.4).

## Why the lamps stayed dark (root cause found 2026-08-26)
**The alarm never fired on a real detection.** Log showed repeated
`[SG_ALARM] consecutive_matches=1/2 (alarm_active=False)` and zero
`THRESHOLD REACHED` lines all evening: the car passes through zone cell 5 in
~5 s, matching only ONE frame while `require_frames = 2`
(`settings.detection_require_frames`). Counter resets on any clean frame →
no alarm → no actuator call. The three test alarms (via POST /alarms/test)
DID reach Telegram, proving DB+TG legs work; the actuator leg was never
exercised because `_control_actuators` had **zero logging** — impossible to
tell from logs whether a command was even attempted.

## Fixes applied / still open
- APPLIED: none yet in engine (diagnosis session).
- OPEN options for the threshold problem (owner decision pending):
  a) lower `detection_require_frames` to 1 (noisier), or
  b) raise detection cadence (`detection_detect_every`) so a crossing car is
     seen ≥2 consecutive cycles, or
  c) widen the active zone cell.
- OPEN hygiene issues in `_control_actuators` (fix next touch):
  - add `[SG_ACT]` INFO logs: bindings found per camera, each queue_command
    result, and actuator-engine execution outcome;
  - bindings stored by actuator NAME — rename breaks the binding silently;
    switch to storing actuator IDs;
  - name lookup filters `is_enabled == True` but the actuators table column
    set differs between models — verify which flag actually gates execution.

## Verified test recipe for the actuator leg alone
Fire the test endpoint (`POST /api/v1/sites/{site_id}/alarms/test`) — it runs
the REAL `_trigger_alarm`, which calls `_control_actuators(camera.id, True)`.
Watch for: absence of `[SG_ACT]`/actuator log lines ⇒ binding dict empty or
name mismatch; tinytuya errors ⇒ device credentials/network. Auto-resolve
(`_resolve_alarm` → `_control_actuators(..., False)`) turns lamps off after
`detection_auto_resolve_frames` clean frames (currently 10 ≈ 50 s).
