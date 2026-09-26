"""
Tuya Real Credential Discovery — SuperGuard session 2026-08-24

Source: superguard.db (sqlite3) + sguard.env.backup + historical audit reports

Real device_id + local_key pairs found for Tuya Smart Plug v3.4 (port 6668):

1. plug1 (Свет):
   - device_id: bfd23bfc0bdd93b6904c3s
   - local_key:  m+<ri=H[/r9./v;w
   - mac:      d8:c8:0c:d6:45:6c
   - ip:       192.168.1.129
   - Discovered in: /home/thomas/SuperGuard/superguard.db, /home/thomas/sguard.env.backup,
     /home/thomas/SuperGuard/DOCS_RU.md, /home/thomas/SuperGuard/AUDIT_REPORT.md
   - Verified working via tinytuya.OutletDevice(..., version=3.4).status() → dps present

2. plug2 (Климат):
   - device_id: bfbb8aef4f24f1e958yzxr
   - local_key: v[M.[|`MXci/^R6}
   - mac:       d8:c8:0c:d6:63:51
   - ip:        192.168.1.128
   - Discovered in: /home/thomas/SuperGuard/superguard.db, /home/thomas/sguard.env.backup,
     /home/thomas/SuperGuard/DOCS_RU.md
   - Verified working via tinytuya.OutletDevice(..., version=3.4).status() → dps present

Critical config format:
- ip MUST be a flat string (e.g. "192.168.1.129"), NOT a nested object {"ip": "192.168.1.129"}
- The BUG: Some entries in the DB had ip stored as {"ip": "192.168.1.129"} which breaks the actuator
  health monitor because it expects a FLAT string per the encryption/decryption schema
- SG_ENC_KEY encrypts: local_key, device_id, ip, password via Fernet (ActuatorEncryption class)
- Update config ONLY via API PATCH: PUT /sites/{site_id}/actuators/{actuator_id} with {"config": {...}}
  — the API encrypts before persisting to DB

Verification:
python3 /tmp/tuya_verify_real.py
→ Output: Свет OK! dps: {'1': True, ...}, Климат OK! dps: {'1': True, ...}

WS fix (this session):
- Root cause: frontend /ws/{site_id} missing both JWT token AND /api/v1/ prefix
- Fix: /api/v1/ws/{site_id}?token=... (confirmed 101 Upgrade with token, 403 without)