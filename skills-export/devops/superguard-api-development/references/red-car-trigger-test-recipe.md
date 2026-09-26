# Red-car trigger test recipe (proves alarms actually fire)

When the user says "go catch the red car" or suspects alarms never fire, do NOT
trust unit-filter tests alone. The alarm trigger decision lives in
`DetectionEngine._process_camera` (fetch → pipeline.process →
consecutive-match timer → `_trigger_alarm`), and a real bug there (missing
`self.alert_duration`) silently killed all alarms while the server looked
healthy. Symptom: `/health` OK, logs flow, but `matches=N` forever and no
`[SG_ALARM]` line.

## Reproduction without a live camera
Write a test that drives `_process_camera` with a mocked frame source + mocked
DB, and asserts an `Alarm` row with state `triggered` is added. Key points:

- Build a real `DetectionPipeline` with a `MagicMock` `YOLODetector` whose
  `.detect` returns one box class `2` (car) at the zone-5 cell center.
- `ColorFilter` red ranges: `([0,60,80],[10,255,255]), ([170,60,80],[180,255,255])`,
  `min_color_fraction=0.15`. `ZoneFilter(rows=3,cols=3,cell=5)`.
- Synthesize a frame: `np.full((480,640,3),128)` then `cv2.rectangle` a filled
  `(0,0,255)` blob at ~(0.42–0.58) of w/h.
- Patch `engine._fetch_camera_frame` → `async def fake_fetch(camera): return frame`.
- Mock `get_db` as an async generator yielding a `MagicMock` DB. Make
  `db.flush` assign an `id` to added objects (the real `Alarm.id` is generated
  on flush; without it `alarm.id[:8]` in `_trigger_alarm` raises TypeError).
- Set `engine.alert_duration = 0.0` for an immediate trigger, run ≥5 frames.
- Assert `state.alarm_active is True` and `db.add` received an `Alarm` with
  `.state == AlarmState.triggered`.

The committed test is `tests/test_red_car_end_to_end.py`. The filter-only
smoke is `tests/test_red_car_smoke.py` (red-in-zone → match, blue → none,
out-of-zone → none). Both must stay green.

## Why this matters
A missing `self.<attr>` used only inside the detection loop fails at the FIRST
match, not at import or startup — so the server appears fine. After any change
to `DetectionEngine.__init__` or the trigger gate, re-run these two tests.
