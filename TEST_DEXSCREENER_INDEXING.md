# DexScreener Indexing Time Test

## Overview

This test script measures **actual DexScreener indexing times** for newly created tokens to determine the optimal `WAIT_TIME_SECONDS` value for Scenario 2.

## Logic Behind the Test

### Problem Statement
We need to know: **How long does DexScreener take to index social links (website and Twitter) for newly created tokens?**

### Test Approach

1. **Real-Time Token Detection**
   - Connects to PumpPortal WebSocket (`wss://pumpportal.fun/api/data`)
   - Listens for new token creation events (`txType: "create"`)
   - Captures the exact timestamp when a token is created

2. **Periodic DexScreener Checks**
   - When a new token is detected, starts monitoring its DexScreener status
   - Checks DexScreener API at specific intervals:
     - **Early checks (frequent)**: 5s, 10s, 15s, 20s, 30s
     - **Medium checks**: 45s, 60s
     - **Later checks**: 90s, 120s
     - **Extended checks**: 150s, 180s, 240s, 300s
   - Total monitoring duration: **5 minutes per token**

3. **Tracking Milestones**
   For each check, records:
   - ✅ **Pair Found**: Token appears in DexScreener (pair exists)
   - ✅ **Info Field Exists**: The `info` field appears (social links can exist)
   - ✅ **Website Found**: At least one website URL is present
   - ✅ **Twitter Found**: Twitter/X link is present
   - 🎉 **Both Links Found**: Both website AND Twitter are available (critical for Scenario 2)

4. **Data Collection**
   - Records timestamps for each milestone
   - Saves all check results to a JSON file
   - Calculates the **minimum wait time** needed to reliably find both links

## How to Run the Test

### Step 1: Ensure Dependencies
```bash
# These should already be installed if the bot works
pip install websocket-client requests
```

### Step 2: Run the Test Script
```bash
python3 test_dexscreener_indexing_time.py
```

### Step 3: Let It Run
- The script will run indefinitely, monitoring new tokens
- Each token is monitored for 5 minutes
- Results are saved automatically to a JSON file

### Step 4: Collect Multiple Samples
For statistical validity, collect data on **10-20 tokens**:
- Run the script during active hours (when many tokens are created)
- Let it run for 1-2 hours to collect multiple samples
- Each token generates one entry in the results file

### Step 5: Analyze Results
The JSON file contains:
```json
{
  "mint": "token_address",
  "created_at": "2025-01-XX...",
  "checks": [
    {
      "check_seconds": 5,
      "actual_seconds": 5.2,
      "pair_found": false,
      "info_field_exists": false,
      ...
    },
    ...
  ],
  "milestones": {
    "pair_first_seen": 12.5,
    "info_first_seen": 45.3,
    "website_first_seen": 78.2,
    "twitter_first_seen": 82.1,
    "both_links_first_seen": 82.1
  }
}
```

## Interpreting Results

### Key Metrics

1. **Pair First Seen**: How long until DexScreener detects the token pair
   - Expected: 5-30 seconds

2. **Info Field First Seen**: How long until the `info` field appears
   - This is when social links *can* exist
   - Expected: 30-120 seconds

3. **Both Links First Seen**: How long until **both** website AND Twitter are available
   - **This is the critical metric for Scenario 2**
   - This determines the minimum `WAIT_TIME_SECONDS`

### Recommended Wait Time Calculation

After collecting data on multiple tokens, calculate:

```python
# Find the maximum time across all tokens
max_time = max([r["milestones"]["both_links_first_seen"] 
                for r in results 
                if r["milestones"]["both_links_first_seen"] is not None])

# Add safety margin (e.g., 10-20 seconds)
recommended_wait = int(max_time) + 20
```

**Example:**
- Token 1: Both links found at 65s
- Token 2: Both links found at 78s
- Token 3: Both links found at 82s
- Token 4: Both links found at 95s
- **Maximum: 95 seconds**
- **Recommended: 95 + 20 = 115 seconds (round to 120s)**

## Expected Outcomes

### Best Case Scenario
- Both links appear within 30-60 seconds
- **Recommended**: `WAIT_TIME_SECONDS=60-90`

### Typical Scenario
- Both links appear within 60-120 seconds
- **Recommended**: `WAIT_TIME_SECONDS=120-150`

### Worst Case Scenario
- Both links take 120-180+ seconds
- Some tokens never get links indexed
- **Recommended**: `WAIT_TIME_SECONDS=180-240`

## Important Notes

1. **Not All Tokens Will Have Links**
   - Some tokens legitimately don't have social links
   - The test tracks when links appear, not when tokens should be rejected

2. **Variability**
   - Indexing time can vary based on:
     - DexScreener's current load
     - Token popularity (more popular tokens may be indexed faster)
     - Network conditions

3. **Sample Size**
   - **Minimum**: 5 tokens for rough estimate
   - **Recommended**: 10-20 tokens for reliable data
   - **Optimal**: 50+ tokens for statistical confidence

4. **Time of Day**
   - Run tests during peak hours (when many tokens are created)
   - This reflects real-world usage conditions

## Next Steps After Testing

1. **Analyze the JSON file** to find the maximum "both_links_first_seen" time
2. **Add a safety margin** (10-20 seconds) to account for variability
3. **Update `.env`** with the recommended `WAIT_TIME_SECONDS` value
4. **Test the bot** with the new value to verify it works correctly

## Example Output

```
[18:30:15] 🆕 NEW TOKEN DETECTED: 4VaTs9Ss7X8...
[18:30:15] 🎯 STARTING MONITORING: 4VaTs9Ss7X8...

[18:30:20] ⏱️  Check at +5.2s (target: 5s)
  ⏳ Pair: Not found yet

[18:30:25] ⏱️  Check at +10.1s (target: 10s)
  ⏳ Pair: Not found yet

[18:30:30] ⏱️  Check at +15.3s (target: 15s)
  ✅ Pair: Found | ❌ Info field: Not available yet

[18:30:45] ⏱️  Check at +45.5s (target: 45s)
  ✅ Pair: Found | ✅ Info: Available
     Websites: 1 | Socials: 2
     ✅ Website: Found
     ✅ Twitter: Found
  🎉 COMPLETE: Both website and Twitter found at +45.5s

📊 MONITORING COMPLETE: 4VaTs9Ss7X8
Key Milestones:
  ✅ Pair first seen: 12.5s
  ✅ Info field first seen: 32.1s
  ✅ Website first seen: 32.1s
  ✅ Twitter first seen: 45.5s
  🎉 Both links first seen: 45.5s
  💡 RECOMMENDED WAIT_TIME_SECONDS: 55s
```

This provides **data-driven recommendations** instead of guessing!

