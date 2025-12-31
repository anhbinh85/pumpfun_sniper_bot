# SCENARIO=2 Twitter Kaito + Groq Integration Plan

## Current Flow (Before Integration)

```
Token Created (0s)
  ↓
Dev Spend Filter (instant)
  ↓
Save to DB (PENDING)
  ↓
Wait 120s (WAIT_TIME_SECONDS)
  ↓
DexScreener Check (1-2s)
  ├─ No website → REJECT
  ├─ No Twitter → REJECT
  └─ Both found → BUY immediately
```

## New Enhanced Flow (After Integration)

```
Token Created (0s)
  ↓
Dev Spend Filter (instant)
  ↓
Save to DB (PENDING)
  ↓
Wait 120s (WAIT_TIME_SECONDS)
  ↓
DexScreener Check (1-2s)
  ├─ No website → REJECT
  └─ No Twitter → REJECT
  ↓
Both links found → Continue
  ↓
Twitter Kaito API Search (1-2s)
  - Search by contract address
  - Calculate engagement metrics
  ↓
Fetch Market Data from DexScreener (0.5s)
  - Price, volume, market cap, transactions
  ↓
Groq Analysis Pipeline (10-20s total)
  ├─ Website Quality Analysis (2-5s)
  ├─ Sentiment Analysis (2-5s) [parallel possible]
  ├─ Trend Analysis (2-5s) [parallel possible]
  └─ Final Assessment (2-5s)
  ↓
Decision
  ├─ Groq recommends BUY + confidence ≥ threshold → BUY
  └─ Else → REJECT
```

**Total Time:** ~125-145 seconds from token creation to BUY decision

## Files to Create

### 1. `twitter_kaito_client.py`
**Purpose:** Wrapper for Twitter Kaito API interactions

**Key Functions:**
- `search_tweets_by_contract(contract_address: str) -> Optional[Dict]`
  - Searches Twitter for tweets mentioning the contract address
  - Returns tweets list, metrics (mentions, engagement, velocity, etc.)
  - Handles errors gracefully

**Dependencies:**
- `requests` library
- `TWITTER_KAITO_API_KEY` from Config

---

### 2. `groq_client.py`
**Purpose:** Wrapper for Groq API analysis calls

**Key Functions:**
- `analyze_website_quality(website_url: str) -> Optional[Dict]`
- `analyze_sentiment(tweets: List[Dict], token_name: str, market_data: Optional[Dict]) -> Optional[Dict]`
- `analyze_trend(tweets: List[Dict], token_name: str, market_data: Optional[Dict]) -> Optional[Dict]`
- `final_assessment(website_analysis, sentiment_analysis, trend_analysis, twitter_metrics, token_name, market_data) -> Optional[Dict]`

**Features:**
- All functions use predictive analysis prompts (not reactive)
- Error handling with graceful fallbacks
- JSON parsing with fallback for markdown-wrapped responses
- Timeout handling (30s per request)

**Dependencies:**
- `requests` library
- `GROQ_API_KEY`, `GROQ_MODEL`, `GROQ_ENABLED` from Config

---

## Files to Modify

### 1. `config.py`
**Add New Configuration Variables:**

```python
# Twitter Kaito API Configuration
TWITTER_KAITO_API_KEY: str = os.getenv("TWITTER_KAITO_API_KEY", "")

# Groq API Configuration
GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
GROQ_ENABLED: bool = os.getenv("GROQ_ENABLED", "true").lower() == "true"
GROQ_MODEL: str = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
GROQ_MIN_CONFIDENCE: int = int(os.getenv("GROQ_MIN_CONFIDENCE", "70"))
GROQ_WEBSITE_WEIGHT: int = int(os.getenv("GROQ_WEBSITE_WEIGHT", "30"))
GROQ_SENTIMENT_WEIGHT: int = int(os.getenv("GROQ_SENTIMENT_WEIGHT", "40"))
GROQ_TREND_WEIGHT: int = int(os.getenv("GROQ_TREND_WEIGHT", "30"))
```

**Update Scenario Description:**
```python
# 2 = DexScreener Mode (Wait -> Check DexScreener -> Twitter + Groq Analysis -> Buy if recommended)
```

---

### 2. `dexscreener_client.py`
**Add New Function:**

```python
@staticmethod
def get_token_market_data(mint_address: str) -> Optional[Dict]:
    """
    Get market data from DexScreener API (price, volume, market cap, etc.).
    
    Returns:
        Dictionary with market data or None if failed
    """
```

**Returns:**
```python
{
    "priceUsd": float,
    "priceChange24h": float,
    "priceChange1h": float,
    "volume24h": float,
    "marketCap": float,
    "liquidity": float,
    "txns24h": {"buys": int, "sells": int},
    "tokenName": str,
    "tokenSymbol": str
}
```

---

### 3. `dexscreener_worker.py`
**Modify `_process_token()` method:**

**Current Logic (lines 148-159):**
```python
# Step 2: Decision - Both website AND Twitter required
if not has_website:
    # REJECT
if not has_twitter:
    # REJECT
# Both found → BUY immediately
```

**New Logic:**
```python
# Step 2: Both website AND Twitter required
if not has_website or not has_twitter:
    # REJECT (same as before)
    return

# Step 3: Twitter Kaito API Search
twitter_results = TwitterKaitoClient.search_tweets_by_contract(mint)
if not twitter_results:
    # Could not fetch Twitter data - decide: REJECT or continue?
    # Recommendation: REJECT for safety
    return

twitter_metrics = twitter_results.get("metrics", {})
tweets = twitter_results.get("tweets", [])

# Step 4: Fetch Market Data
market_data = DexScreenerClient.get_token_market_data(mint)

# Step 5: Groq Analysis Pipeline
if not Config.GROQ_ENABLED:
    # Groq disabled - skip to BUY (original behavior)
    # Execute BUY
else:
    # Run Groq analysis
    website_analysis = GroqClient.analyze_website_quality(websites[0])
    sentiment_analysis = GroqClient.analyze_sentiment(tweets, token_name, market_data)
    trend_analysis = GroqClient.analyze_trend(tweets, token_name, market_data)
    final_assessment = GroqClient.final_assessment(
        website_analysis, sentiment_analysis, trend_analysis,
        twitter_metrics, token_name, market_data
    )
    
    # Step 6: Decision
    if final_assessment and final_assessment.get("analysis"):
        analysis = final_assessment["analysis"]
        recommendation = analysis.get("recommendation", "REJECT")
        confidence = analysis.get("confidence_score", 0)
        
        if recommendation == "BUY" and confidence >= Config.GROQ_MIN_CONFIDENCE:
            # Execute BUY
        else:
            # REJECT
            print(f"Groq recommendation: {recommendation} (confidence: {confidence})")
            return
    else:
        # Groq analysis failed - decide: REJECT or continue?
        # Recommendation: REJECT for safety
        return
```

**Additional Changes:**
- Extract token name from DexScreener pair data (tokenName/tokenSymbol)
- Add comprehensive logging for each analysis step
- Handle errors gracefully at each step

---

## Configuration (.env) Updates

**Add to `.env` file:**
```env
# Twitter Kaito API Configuration
TWITTER_KAITO_API_KEY=your_twitter_kaito_api_key_here

# Groq API Configuration
GROQ_API_KEY=your_groq_api_key_here
GROQ_ENABLED=true
GROQ_MODEL=llama-3.3-70b-versatile
GROQ_MIN_CONFIDENCE=70
GROQ_WEBSITE_WEIGHT=30
GROQ_SENTIMENT_WEIGHT=40
GROQ_TREND_WEIGHT=30
```

---

## Error Handling Strategy

### Twitter Kaito API Failures
- **API unavailable/timeout:** REJECT (cannot assess without Twitter data)
- **No tweets found:** Continue with empty tweets list (Groq can still analyze website)
- **Rate limiting:** REJECT (avoid overwhelming API)

### Groq API Failures
- **API unavailable/timeout:** REJECT (cannot make informed decision)
- **Individual analysis fails:** Continue with None, let final assessment handle it
- **Final assessment fails:** REJECT (critical step)

### Market Data Failures
- **DexScreener market data unavailable:** Continue with None (Groq can work without it)
- **Partial data available:** Use what's available

---

## Timing Considerations

### Sequential vs Parallel Execution

**Current Plan: Sequential**
- Website Analysis → Sentiment Analysis → Trend Analysis → Final Assessment
- **Total Time:** ~10-20 seconds
- **Pros:** Simpler, easier error handling
- **Cons:** Slower

**Alternative: Parallel (Future Optimization)**
- Run Website, Sentiment, Trend in parallel
- Then Final Assessment
- **Total Time:** ~5-8 seconds
- **Pros:** Faster
- **Cons:** More complex, harder error handling

**Recommendation:** Start with sequential, optimize to parallel later if needed.

---

## Logging and Monitoring

### Key Log Points:
1. Twitter search results (mentions count, engagement metrics)
2. Market data retrieved (price change, volume, market cap)
3. Each Groq analysis result (success/failure, key metrics)
4. Final Groq recommendation (BUY/REJECT, confidence score, reasoning)
5. Final decision (BUY executed or REJECT reason)

### Telegram Notifications:
- Add notification when Groq analysis starts
- Add notification with Groq recommendation before BUY
- Include key metrics (confidence score, risk level, key strengths/risks)

---

## Testing Strategy

### Unit Tests:
1. Test `twitter_kaito_client.py` with known contract addresses
2. Test `groq_client.py` with sample data
3. Test `dexscreener_client.get_token_market_data()` with known tokens

### Integration Tests:
1. Test full flow with a known token (using test script)
2. Test error scenarios (API failures, timeouts, invalid data)
3. Test with `GROQ_ENABLED=false` (should skip to BUY)

### Production Testing:
1. Monitor first few tokens with detailed logging
2. Track Groq recommendation accuracy
3. Adjust `GROQ_MIN_CONFIDENCE` threshold based on results

---

## Migration Path

### Phase 1: Create New Files (No Breaking Changes)
- Create `twitter_kaito_client.py`
- Create `groq_client.py`
- Add configuration variables (with defaults)

### Phase 2: Update DexScreener Client
- Add `get_token_market_data()` function
- Test independently

### Phase 3: Integrate into Worker (Feature Flag)
- Add `GROQ_ENABLED` flag
- When `GROQ_ENABLED=false`, use old flow (BUY immediately)
- When `GROQ_ENABLED=true`, use new flow (Groq analysis)

### Phase 4: Testing and Tuning
- Test with real tokens
- Adjust thresholds and weights
- Monitor performance

### Phase 5: Enable by Default
- Set `GROQ_ENABLED=true` as default
- Remove old flow (optional cleanup)

---

## Key Design Decisions

### 1. Predictive vs Reactive Analysis
- **Choice:** Predictive (identify pump potential BEFORE it pumps)
- **Rationale:** User requirement - want to catch tokens early

### 2. Groq Analysis Mandatory or Optional
- **Choice:** Optional (via `GROQ_ENABLED` flag)
- **Rationale:** Allows graceful degradation if Groq API is down

### 3. Failure Mode (Groq API down)
- **Choice:** REJECT (fail-safe)
- **Rationale:** Better to miss opportunity than make uninformed decision

### 4. Market Data Requirement
- **Choice:** Optional (continue without it if unavailable)
- **Rationale:** Groq can still analyze without market data, just less context

### 5. Parallel vs Sequential Groq Calls
- **Choice:** Sequential (initially)
- **Rationale:** Simpler, easier to debug, can optimize later

---

## Success Metrics

### Performance Metrics:
- Average time from token creation to BUY decision: < 150 seconds
- Groq API success rate: > 95%
- Twitter API success rate: > 95%

### Quality Metrics:
- Groq recommendation accuracy (track over time)
- Confidence score distribution
- Buy vs Reject ratio

---

## Next Steps

1. ✅ Review and approve plan
2. ⏭️ Create `twitter_kaito_client.py`
3. ⏭️ Create `groq_client.py`
4. ⏭️ Update `config.py` with new variables
5. ⏭️ Update `dexscreener_client.py` with market data function
6. ⏭️ Update `dexscreener_worker.py` with new logic
7. ⏭️ Test with known tokens
8. ⏭️ Deploy and monitor

---

## Questions to Resolve

1. **Groq API failure behavior:** REJECT (current plan) or continue with old flow?
2. **Twitter API failure behavior:** REJECT (current plan) or continue without Twitter data?
3. **Market data failure behavior:** Continue without it (current plan) or REJECT?
4. **Parallel execution:** Start with sequential (current plan) or implement parallel from start?
5. **Token name extraction:** Use DexScreener tokenName/symbol or extract from website URL?

