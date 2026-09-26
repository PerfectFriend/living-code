# Optimizer Loop — Continuous Config Testing and Ranking

**Interval:** 5 minutes (configurable via OPTIMIZER_INTERVAL env var)

**Scope:** Test all active configs in registry, re-rank, promote/demote/archive, restart services with new PRIMARY configs.

---

## 1. Cycle Overview

Each optimization cycle follows this sequence:

```
┌─────────────────────────────────────────┐
│ 1. FETCH active configs (limit 20)      │
│ 2. PARALLEL test each config (max 10)   │
│ 3. UPDATE registry with metrics         │
│ 4. RE-RANK by score                     │
│ 5. PROMOTE/DEMOTE/ARCHIVE               │
│ 6. RESTART services with new PRIMARY    │
│ 7. SLEEP interval                       │
└─────────────────────────────────────────┘
```

---

## 2. Detailed Steps

### Step 1: Fetch Active Configs
```bash
# Get up to 20 active configs, ordered by current success_rate DESC
CONFIGRESULTS=$(sqlite3 "$REGISTRY_DB" \
  "SELECT config_hash, protocol, config_json FROM config_registry \
   WHERE is_active = 1 ORDER BY success_rate DESC LIMIT 20;")
```

**If no active configs:**
- Log "No active configs in registry. Optimization complete."
- Exit 0

**Output format:** `config_hash|protocol|config_json` per line

---

### Step 2: Parallel Test Each Config
Test up to 20 configs in parallel, maximum 10 concurrent processes.

**Test function (test_config):**
```bash
test_config() {
  local config_hash="$1"
  local protocol="$2"
  local config_json="$3"
  local test_id=$(mktemp /tmp/optimizer-test-XXXX.json)
  local result_file="$WORK_DIR/result-$config_hash.json"
  
  # Write config to temp file
  echo "$config_json" > "$WORK_DIR/test-config-$config_hash.json"
  
  # Run Xray test with timeout
  local test_result
  test_result=$(timeout "$TEST_TIMEOUT" \
    "$XRAY_BIN" run -c "$WORK_DIR/test-config-$config_hash.json" \
    2>"$WORK_DIR/test-error-$config_hash.log" || echo "TIMEOUT/CRASH")
  
  # Extract metrics from test result
  local success=0
  local latency_ms=0
  local bandwidth_mbps=0
  
  # Check for success indicators
  if echo "$test_result" | grep -qi "success\|all ok\|connected\|routing ok"; then
    success=1
  fi
  
  # Extract p99 latency if present (format: "p99: 42.5ms" or "latency: 42.5ms")
  if echo "$test_result" | grep -Pq '[0-9]+\.[0-9]+ms'; then
    latency_ms=$(echo "$test_result" | grep -oP '[0-9]+\.[0-9]+ms' | \
      head -1 | tr -d 'ms')
    # Ensure integer
    latency_ms=$(printf "%.0f" "$latency_ms")
  fi
  
  # Extract bandwidth if present (format: "throughput: 15.3 Mbps" or "bandwidth: 15.3 Mbps")
  if echo "$test_result" | grep -Pq '[0-9]+\.[0-9]+ Mbps'; then
    bandwidth_mbps=$(echo "$test_result" | grep -oP '[0-9]+\.[0-9]+ Mbps' | \
      head -1 | tr -d ' Mbps')
  fi
  
  # Clean up temp config
  rm -f "$WORK_DIR/test-config-$config_hash.json"
  
  # Output result as JSON line
  echo "{\"config_hash\":\"$config_hash\",\"protocol\":\"$protocol\",\"success\":$success,\
\"latency_ms\":$latency_ms,\"bandwidth_mbps\":$bandwidth_mbps,\"timestamp\":$(date +%s)}"
  rm -f "$test_id"
}
```

**Parallel execution:**
```bash
# Execute tests in parallel, max 10 concurrent
EXECUTED=0
PID_FILES=()

while IFS='|' read -r hash protocol json; do
  # Run test in background
  test_result=$(test_config "$hash" "$protocol" "$json" &
  PID=$!
  PID_FILES+=("$PID")
  EXECUTED=$((EXECUTED + 1))
  
  # Enforce max concurrency
  if [ "$EXECUTED" -ge $MAX_CONCURRENT ]; then
    # Wait for any one to finish
    wait -n "${PID_FILES[@]}" 2>/dev/null
    # Reap finished PIDs
    NEW_PIDS=()
    for pid in "${PID_FILES[@]}"; do
      if kill -0 "$pid" 2>/dev/null; then
        NEW_PIDS+=("$pid")
      fi
    done
    PID_FILES=("${NEW_PIDS[@]}")
    EXECUTED=${#PID_FILES[@]}
  fi
done <<< "$CONFIGRESULTS"
  
# Wait for all remaining tests to complete
for pid in "${PID_FILES[@]}"; do
  wait "$pid" 2>/dev/null
done
```

**Result collection:**
```bash
# Collect all result JSON lines
RESULT_LINES=()
while in_wait; do  # pseudo-code - actual implementation reads from temp files
  # Each test writes its JSON result to a known path
  # Collect all results
done
```

**Simpler approach:** Each `test_config` function echoes its JSON result, and we capture all output.

```bash
# Capture all results
RESULTS_OUTPUT=$(bash -c "
  # Run all tests and capture output
  for hash protocol json in $CONFIGRESULTS; do
    test_config \"$hash\" \"$protocol\" \"$json\"
  done
")

RESULT_LINES=($(echo "$RESULTS_OUTPUT" | grep -v '^$'))
```

---

### Step 3: Update Registry with Metrics
For each test result, update the config_registry table:

```bash
for result_line in "${RESULT_LINES[@]}"; do
  RESULT=$(echo "$result_line" | python3 -c "import sys,json; print(json.load(sys.stdin))" 2>/dev/null) || continue
  
  local_hash=$(echo "$RESULT" | python3 -c "import json,sys; print(json.load(sys.stdin)['config_hash'])" 2>/dev/null) || continue
  local_success=$(echo "$RESULT" | python3 -c "import json,sys; print(json.load(sys.stdin)['success'])" 2>/dev/null) || continue
  local_latency=$(echo "$RESULT" | python3 -c "import json,sys; print(json.load(sys.stdin)['latency_ms'])" 2>/dev/null) || continue
  local_bandwidth=$(echo "$RESULT" | python3 -c "import json,sys; print(json.load(sys.stdin)['bandwidth_mbps'])" 2>/dev/null) || continue
  local_timestamp=$(echo "$RESULT" | python3 -c "import json,sys; print(json.load(sys.stdin)['timestamp'])" 2>/dev/null) || continue
  
  # Update or insert config into registry
  # Use INSERT OR REPLACE since config_hash is UNIQUE
  sqlite3 "$REGISTRY_DB" <<SQL
    INSERT OR REPLACE INTO config_registry 
      (config_hash, protocol, config_json, success_rate, avg_latency_ms, 
       bandwidth_mbps, last_tested, test_count, is_active, updated_at)
    VALUES 
      ('$local_hash', '$protocol', '$config_json_for_this_protocol',
       CASE WHEN test_count = 0 THEN $local_success ELSE 
         (success_rate * test_count + $local_success) / (test_count + 1)
       END,
       CASE WHEN test_count = 0 THEN $local_latency ELSE 
         (avg_latency_ms * test_count + $local_latency) / (test_count + 1)
       END,
       CASE WHEN test_count = 0 THEN $local_bandwidth ELSE 
         (bandwidth_mbps * test_count + $local_bandwidth) / (test_count + 1)
       END,
       $local_timestamp, $local_timestamp + 1, 
       CASE WHEN test_count = 0 THEN 1 ELSE test_count + 1 END,
       CASE WHEN test_count = 0 THEN 1 
            WHEN $local_success = 1 AND success_rate < 0.8 THEN 1  -- promote chance
            WHEN $local_success = 0 AND success_rate > 0.5 THEN 0   -- demote chance
            ELSE is_active END,
       strftime('%s','now'));
SQL
done
```

**Simplified numeric update (no Python dependency):**
```bash
# Bash-only update using shell arithmetic
sqlite3 "$REGISTRY_DB" <<SQL
  UPDATE config_registry SET
    success_rate = (success_rate * test_count + $local_success) / (test_count + 1),
    avg_latency_ms = (avg_latency_ms * test_count + $local_latency) / (test_count + 1),
    bandwidth_mbps = (bandwidth_mbps * test_count + $local_bandwidth) / (test_count + 1),
    last_tested = $local_timestamp,
    test_count = test_count + 1,
    is_active = CASE WHEN $local_success = 1 AND success_rate < 0.8 THEN 1
                     WHEN $local_success = 0 AND success_rate > 0.5 THEN 0
                     ELSE is_active END,
    updated_at = strftime('%s','now')
  WHERE config_hash = '$local_hash';
SQL
```

---

### Step 4: Re-Rank by Score
Calculate new scores for all configs and reorder.

**Score formula:**
```
raw_score = 0.4 * (1 / (avg_latency_ms + 1)) + 0.3 * bandwidth_mbps + 0.2 * success_rate + 0.1 * stability

stability = 1.0 - ABS(latency_variance / latency_mean)
if test_count < 3: stability = 1.0

final_score = raw_score / (1 + LOG(test_count + 1))
```

**SQL-based ranking (approximate, since SQLite lacks some math functions):**
```sql
-- Add temporary score column for this cycle
UPDATE config_registry SET 
  raw_score = 0.4 * (1.0 / (avg_latency_ms + 1)) + 
              0.3 * bandwidth_mbps + 
              0.2 * success_rate + 
              0.1,  -- stability approximated as 1.0
  final_score = raw_score / (1.0 + LOG(test_count + 1))
WHERE is_active = 1;
```

**In bash (pure, no Python/SQL math extensions):**
```bash
# Calculate score for each config in a loop
calculate_score() {
  local latency=$1  # avg_latency_ms
  local bandwidth=$2  # bandwidth_mbps
  local success=$3  # success_rate (0-1)
  local tests=$4  # test_count
  
  # raw_score components
  local w1_latency=$(echo "scale=4; 0.4 * (1.0 / ($latency + 1))" | bc)
  local w2_bandwidth=$(echo "scale=4; 0.3 * $bandwidth" | bc)
  local w3_success=$(echo "scale=4; 0.2 * $success" | bc)
  local w4_stability=1.0  -- approximate
  
  local raw_score=$(echo "scale=4; $w1_latency + $w2_bandwidth + $w3_success + $w4_stability" | bc)
  
  # final_score with diminishing returns
  local final_score=$(echo "scale=4; $raw_score / (1.0 + l($tests + 1))" | bc -l 2>/dev/null || echo "0")
  
  echo "$final_score"
}
```

*Note: bc may not be available; fall back to Python one-liner or approximate integer scoring.*

**Practical bash approach (integer-based, no float dependency):**
```bash
# Score = (400 / (latency + 1)) + (30 * bandwidth) + (20 * success_rate * 100) 
#        / (1 + test_count / 10)
# Higher is better

calculate_integer_score() {
  local latency=$1  # in ms (e.g., 42)
  local bandwidth=$2  # in Mbps (e.g., 50.5 → 50)
  local success=$3  # in percent (e.g., 85 → 85)
  local tests=$4  # test_count
  
  # Component 1: latency (400 / (latency + 1)), cap at 400
  local comp1=$(( 400 / (latency + 1) ))
  
  # Component 2: bandwidth (30 * bandwidth_mbps)
  local comp2=$(( 30 * bandwidth ))
  
  # Component 3: success rate (20 * success_percent)
  local comp3=$(( 20 * success ))
  
  # Component 4: test count penalty (divide by 1 + tests/10)
  # For first 10 tests: divide by 1-2; after 10: gradually approach 2
  local divider=$(( 1 + tests / 10 ))
  local comp4=$(( (comp1 + comp2 + comp3) / divider ))
  
  echo "$comp4"
}
```

---

### Step 5: Promote/Demote/Archive
Apply lifecycle thresholds to update `is_active` status.

**SQL promotion/demotion:**
```sql
-- Promote to PRIMARY (success_rate > 80%, test_count >= 10, latency < 100ms)
UPDATE config_registry SET is_active = 1 WHERE
  success_rate > 0.8 AND test_count >= 10 AND avg_latency_ms < 100 AND is_active = 0;

-- Demote to DEGRADED (success_rate 50-80% OR test_count < 5)
UPDATE config_registry SET is_active = 0 WHERE
  (success_rate BETWEEN 0.5 AND 0.8 OR test_count < 5) AND is_active = 1;

-- Archive (success_rate = 0% for 7+ days, test_count >= 5)
UPDATE config_registry SET is_active = 0 WHERE
  success_rate = 0 AND last_tested < strftime('%s','now') - 604800 AND test_count >= 5;
```

**Service restart with new PRIMARY configs:**
```bash
# Get top 3 PRIMARY configs
PRIMARY_CONFIGS=$(sqlite3 "$REGISTRY_DB" \
  "SELECT config_hash FROM config_registry WHERE is_active = 1 ORDER BY success_rate DESC, avg_latency_ms ASC LIMIT 3;")

# Restart Xray with best config
BEST_CONFIG_HASH=$(echo "$PRIMARY_CONFIGS" | head -1)
BEST_CONFIG_JSON=$(sqlite3 "$REGISTRY_DB" \
  "SELECT config_json FROM config_registry WHERE config_hash = '$BEST_CONFIG_HASH';")

# Write best config and restart
echo "$BEST_CONFIG_JSON" > "$XRAY_DIR/config.json"
systemctl --user restart paranoidx-xray.service
```

---

### Step 6: Sleep Interval
```bash
sleep "${OPTIMIZER_INTERVAL:-300}"  # 300 seconds = 5 minutes default
```

Then loop back to Step 1.

---

## 3. Auto-Subscription Update (Optional)
If `AUTO_UPDATE_SUBSCRIPTIONS=1` is set:

**Step 7 (within the cycle, after step 5):**
```bash
# Fetch subscriptions if enabled
if [ "${AUTO_UPDATE_SUBSCRIPTIONS:-0}" = "1" ]; then
  # Run subscription fetcher
  bash /home/thomas/ParanoidX/scripts/subscription-fetcher.sh
  
  # Parse and add new configs to registry
  # ... (each parsed config INSERT OR IGNORE into config_registry)
  
  # Test new configs in next cycle
fi
```

**subscription-fetcher.sh** (high-level overview):
```bash
# Supported URL sources:
# 1. GitHub raw files (topic: v2ray-subscription, clash-config, xray-config)
# 2. Base64-encoded subscription strings
# 3. Plain text config files

# Parse each server entry
# Supported formats: vmess://, vless://, ss://, trojan://, wireguard://, hy2://

# For each parsed config:
# 1. Compute config_hash = SHA256(canonical_json)
# 2. INSERT OR IGNORE into config_registry (source = 'subscription')
# 3. Test in next optimization cycle

# Example GitHub fetch:
curl -sS "https://raw.githubusercontent.com/${GITHUB_USER}/${GITHUB_REPO}/main/subscriptions.txt" \
  | while read -r url; do
    [ -z "$url" ] && continue
    # Detect format and parse
    # Add to registry
  done
```