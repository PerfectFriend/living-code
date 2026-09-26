# Config Registry Schema — SQLite + Scoring Algorithm

**Database path:** `~/.local/share/ParanoidX/Configs.db`

**Schema (executed on first run via bootstrap):**
```sql
CREATE TABLE IF NOT EXISTS config_registry (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  protocol TEXT NOT NULL,
  config_hash TEXT UNIQUE NOT NULL,
  config_json TEXT NOT NULL,
  source TEXT,
  success_rate REAL DEFAULT 0,
  avg_latency_ms INTEGER,
  bandwidth_mbps REAL,
  last_tested INTEGER,
  test_count INTEGER DEFAULT 0,
  is_active BOOLEAN DEFAULT 1,
  created_at INTEGER DEFAULT (strftime('%s','now')),
  updated_at INTEGER DEFAULT (strftime('%s','now'))
);
CREATE INDEX IF NOT EXISTS idx_protocol_active ON config_registry(protocol, is_active);
CREATE INDEX IF NOT EXISTS idx_success_rate ON config_registry(success_rate DESC);
```

**Field descriptions:**

| Field | Type | Description |
|-------|------|-------------|
| `id` | INTEGER | Auto-increment primary key |
| `protocol` | TEXT | Protocol name: `wireguard`, `openvpn`, `hysteria2`, `vless`, `vmess`, `trojan`, `ss` |
| `config_hash` | TEXT | SHA256 of canonical config JSON (unique constraint) |
| `config_json` | TEXT | Full parsed protocol config |
| `source` | TEXT | How config was added: `manual`, `bootstrap`, `subscription`, `generated` |
| `success_rate` | REAL | Ratio of successful tests to total tests (0.0 - 1.0) |
| `avg_latency_ms` | INTEGER | Average p99 RTT across all tests, in milliseconds |
| `bandwidth_mbps` | REAL | Sustained throughput measured in Mbps |
| `last_tested` | INTEGER | Unix timestamp of last test run |
| `test_count` | INTEGER | Total number of tests run for this config |
| `is_active` | BOOLEAN | Whether this config is currently in the ACTIVE/PRIMARY pool |
| `created_at` | INTEGER | Unix timestamp when config was first added |
| `updated_at` | INTEGER | Unix timestamp of last registry update |

**Index recommendations:**
- `idx_protocol_active`: Filters by protocol + active status for optimizer queries
- `idx_success_rate`: Sorts by success_rate DESC for promote/demote decisions

**Scoring algorithm (applied by optimizer.sh):**
```
raw_score = w1 * (1 / (latency_ms + 1)) + w2 * bandwidth_mbps + w3 * success_rate + w4 * stability

where:
- w1 = 0.4 (latency weight, higher priority)
- w2 = 0.3 (bandwidth weight)
- w3 = 0.2 (success rate weight)
- w4 = 0.1 (stability weight, optional)

stability = 1.0 - ABS(latency_variance / latency_mean)
if test_count < 3: stability = 1.0 (no variance data yet)

final_score = raw_score / (1 + log10(test_count + 1))
— diminishing returns for very old configs; re-test configs > 30 days old
```

**Lifecycle promotion/demotion thresholds:**

| State | Criteria |
|-------|----------|
| NEW | Config added to registry (initial test pass) |
| TESTING | First 3 tests completed, success_rate stabilizing |
| ACTIVE | success_rate > 50% over last 5 tests |
| PRIMARY | success_rate > 80% over last 10 tests AND avg_latency_ms < 100 AND test_count >= 10 |
| DEGRADED | success_rate 50-80% over last 5 tests OR test_count < 5 |
| ARCHIVED | success_rate = 0% for 7+ consecutive days AND days_in_archive >= 7 |

**Registry maintenance queries (run by optimizer.sh):**

```sql
-- Promote configs to PRIMARY
UPDATE config_registry 
SET is_active = 1, updated_at = strftime('%s','now')
WHERE success_rate > 0.8 
  AND test_count >= 10 
  AND avg_latency_ms < 100 
  AND is_active = 1;

-- Demote to DEGRADED
UPDATE config_registry 
SET is_active = 0, updated_at = strftime('%s','now')
WHERE success_rate BETWEEN 0.5 AND 0.8 
  OR test_count < 5;

-- Archive configs with 0% success for 7+ days
UPDATE config_registry 
SET is_active = 0, updated_at = strftime('%s','now')
WHERE success_rate = 0 
  AND last_tested < strftime('%s','now') - 604800  -- 7 days ago
  AND test_count >= 5;

-- Clean up old archived configs (> 30 days)
DELETE FROM config_registry 
WHERE is_active = 0 
  AND created_at < strftime('%s','now') - 2592000;  -- 30 days ago
```

**Maintenance cycle (optimizer.sh):**
1. Run all test queries against active configs (max 20, parallel, 10s timeout)
2. Update each config's metrics in the registry
3. Run the promotion/demotion/archival queries above
4. Restart services with new PRIMARY configs
5. If subscriptions enabled: fetch → parse → test → INSERT OR IGNORE into registry
6. Save registry, exit

**Verification queries:**
```sql
-- Check active configs count
SELECT COUNT(*) FROM config_registry WHERE is_active = 1;

-- Check PRIMARY configs
SELECT protocol, success_rate, avg_latency_ms, test_count 
FROM config_registry 
WHERE is_active = 1 
ORDER BY success_rate DESC, avg_latency_ms ASC 
LIMIT 3;

-- Check recently archived
SELECT protocol, success_rate, last_tested, test_count
FROM config_registry 
WHERE is_active = 0 AND created_at > strftime('%s','now') - 2592000
ORDER BY last_tested DESC;
```