# Twitter Kaito API Integration Plan for SCENARIO=2

## Overview
Improve SCENARIO=2 filtering by adding Twitter popularity metrics to filter out tokens that have links but no real community engagement.

## Current SCENARIO=2 Flow
1. Filter by dev spend (MIN_DEV_SPEND / MAX_DEV_SPEND)
2. Wait WAIT_TIME_SECONDS (120s) for DexScreener indexing
3. Check DexScreener for website + Twitter links
4. If both found → BUY

**Problem**: Some tokens have both links but are still "bullshit" (no real community interest)

## Proposed Enhanced Flow

### Step 1: Dev Spend Filter (No Change)
- Keep existing MIN_DEV_SPEND / MAX_DEV_SPEND filter

### Step 2: DexScreener Link Check (No Change)
- Wait WAIT_TIME_SECONDS (120s)
- Check for website + Twitter links via DexScreener API

### Step 3: NEW - Twitter Popularity Check
- Extract token symbol/name from DexScreener or token_data
- Search Twitter using Twitter Kaito API for recent mentions
- Calculate popularity metrics
- Apply filters based on engagement thresholds

### Step 4: BUY Decision
- Only proceed if:
  - Dev spend passes ✅
  - Website + Twitter links found ✅
  - Twitter popularity metrics pass ✅

## Twitter Kaito API Endpoints Analysis

Based on the documentation folder, relevant endpoints for token popularity:

### 1. Advanced Search (`/twitter/tweet/advanced_search`)
**Purpose**: Search for tweets mentioning the token
**Use Case**: Find recent tweets about the token to measure buzz

**Search Strategy**:
- Search query: `$TOKEN_SYMBOL OR "TOKEN_NAME"` (e.g., `$BONK OR "Bonk Token"`)
- Query type: `Latest` (most recent tweets)
- Time window: Last 2-4 hours (since token creation)
- Return: List of tweets with engagement metrics

**Metrics to Extract**:
- Total tweet count (mention frequency)
- Total likes across all tweets
- Total retweets across all tweets
- Total replies across all tweets
- Average engagement per tweet
- Unique users mentioning the token

### 2. Get Tweet Replies (`/twitter/tweet/get_replies`)
**Purpose**: Get replies to a specific tweet
**Use Case**: Measure community engagement depth

### 3. Get Tweet Retweeters (`/twitter/tweet/get_retweeters`)
**Purpose**: Get users who retweeted
**Use Case**: Measure reach and amplification

### 4. Get User Info (`/twitter/user/get_user_info`)
**Purpose**: Get follower counts of users mentioning token
**Use Case**: Weight engagement by influencer status

## Recommended Filtering Strategy

### Option A: Simple Engagement Count (Recommended Start)
**Metrics**:
- `MIN_TWITTER_MENTIONS`: Minimum number of unique tweets mentioning token (default: 5)
- `MIN_TOTAL_LIKES`: Minimum total likes across all mentions (default: 20)
- `MIN_TOTAL_RETWEETS`: Minimum total retweets (default: 5)

**Logic**:
```python
if mentions_count < MIN_TWITTER_MENTIONS:
    REJECT: "Too few Twitter mentions"
if total_likes < MIN_TOTAL_LIKES:
    REJECT: "Low engagement (likes)"
if total_retweets < MIN_TOTAL_RETWEETS:
    REJECT: "Low engagement (retweets)"
```

**Pros**: Simple, fast, easy to tune
**Cons**: Doesn't account for quality of mentions

### Option B: Weighted Engagement Score (Advanced)
**Metrics**:
- Calculate engagement score: `(likes * 1) + (retweets * 3) + (replies * 2)`
- Weight by user followers (influencer mentions count more)
- Normalize by time (recent engagement weighted higher)

**Logic**:
```python
engagement_score = calculate_weighted_score(tweets)
if engagement_score < MIN_ENGAGEMENT_SCORE:
    REJECT: "Low weighted engagement score"
```

**Pros**: More sophisticated, catches quality engagement
**Cons**: More complex, requires more API calls

### Option C: Hybrid Approach (Recommended for Production)
**Phase 1**: Quick filter using Option A (simple counts)
**Phase 2**: For tokens passing Phase 1, do deeper analysis (Option B) if needed

**Logic**:
```python
# Quick check
if not passes_simple_engagement_check():
    REJECT

# Optional: Deep dive for edge cases
if on_edge_case():
    if not passes_weighted_engagement_check():
        REJECT
```

## Implementation Plan

### 1. Create `twitter_kaito_client.py`
**File Structure**:
```python
class TwitterKaitoClient:
    BASE_URL = "https://api.twitterapi.io"
    
    @staticmethod
    def search_token_mentions(token_symbol: str, token_name: str, 
                              hours_back: int = 4) -> Dict:
        """
        Search for recent tweets mentioning the token.
        
        Returns:
            {
                "tweets": [...],
                "total_tweets": int,
                "total_likes": int,
                "total_retweets": int,
                "total_replies": int,
                "unique_users": int,
                "engagement_score": float
            }
        """
        pass
    
    @staticmethod
    def calculate_popularity_metrics(tweets: List[Dict]) -> Dict:
        """Calculate aggregated metrics from tweet list."""
        pass
```

### 2. Add Configuration to `config.py`
```python
# Twitter Kaito API Configuration
TWITTER_KAITO_API_KEY: str = os.getenv("TWITTER_KAITO_API_KEY", "")

# Twitter Popularity Filters (Scenario 2)
MIN_TWITTER_MENTIONS: int = int(os.getenv("MIN_TWITTER_MENTIONS", "5"))
MIN_TOTAL_LIKES: int = int(os.getenv("MIN_TOTAL_LIKES", "20"))
MIN_TOTAL_RETWEETS: int = int(os.getenv("MIN_TOTAL_RETWEETS", "5"))
MIN_ENGAGEMENT_SCORE: float = float(os.getenv("MIN_ENGAGEMENT_SCORE", "50.0"))

# Twitter Search Configuration
TWITTER_SEARCH_HOURS_BACK: int = int(os.getenv("TWITTER_SEARCH_HOURS_BACK", "4"))
TWITTER_ENABLE_POPULARITY_FILTER: bool = os.getenv("TWITTER_ENABLE_POPULARITY_FILTER", "true").lower() in ("true", "1", "yes")
```

### 3. Update `dexscreener_worker.py`
**Modified `_process_token` method**:

```python
def _process_token(self, token_record: dict):
    # ... existing DexScreener link checks ...
    
    # Step 3: Twitter Popularity Check (NEW)
    if Config.TWITTER_ENABLE_POPULARITY_FILTER:
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"[{timestamp}] {'='*60}")
        print(f"[{timestamp}] 🔍 STEP 3: TWITTER POPULARITY CHECK")
        print(f"[{timestamp}] {'='*60}")
        
        # Extract token info for search
        token_symbol = token_data.get("symbol", "")
        token_name = token_data.get("name", "")
        
        # Search Twitter for mentions
        twitter_metrics = TwitterKaitoClient.search_token_mentions(
            token_symbol=token_symbol,
            token_name=token_name,
            hours_back=Config.TWITTER_SEARCH_HOURS_BACK
        )
        
        if not twitter_metrics:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ⚠️  Twitter API unavailable - REJECTING for safety")
            self.db_manager.update_status(mint, "REJECTED")
            return
        
        # Apply filters
        if not self._check_twitter_popularity(twitter_metrics):
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ❌ REJECTED: Failed Twitter popularity filters")
            self.db_manager.update_status(mint, "REJECTED")
            return
        
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"[{timestamp}] ✅ Twitter popularity check PASSED")
        print(f"[{timestamp}]    Mentions: {twitter_metrics.get('total_tweets', 0)}")
        print(f"[{timestamp}]    Total Likes: {twitter_metrics.get('total_likes', 0)}")
        print(f"[{timestamp}]    Total Retweets: {twitter_metrics.get('total_retweets', 0)}")
    
    # Step 4: Execute Buy (existing code)
    # ...
```

### 4. Add Helper Method to `dexscreener_worker.py`
```python
def _check_twitter_popularity(self, metrics: Dict) -> bool:
    """Check if token passes Twitter popularity thresholds."""
    total_tweets = metrics.get("total_tweets", 0)
    total_likes = metrics.get("total_likes", 0)
    total_retweets = metrics.get("total_retweets", 0)
    
    if total_tweets < Config.MIN_TWITTER_MENTIONS:
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"[{timestamp}] ❌ Too few mentions: {total_tweets} < {Config.MIN_TWITTER_MENTIONS}")
        return False
    
    if total_likes < Config.MIN_TOTAL_LIKES:
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"[{timestamp}] ❌ Too few likes: {total_likes} < {Config.MIN_TOTAL_LIKES}")
        return False
    
    if total_retweets < Config.MIN_TOTAL_RETWEETS:
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"[{timestamp}] ❌ Too few retweets: {total_retweets} < {Config.MIN_TOTAL_RETWEETS}")
        return False
    
    return True
```

## Search Query Strategy

### Challenge: Finding the Right Search Terms
Tokens may be mentioned by:
1. Symbol: `$TOKEN` (e.g., `$BONK`)
2. Name: Full token name (e.g., "Bonk Token")
3. Mint address: Rare but possible
4. Contract address: Not applicable for Solana (we use mint address)

### Recommended Query Construction
```python
# Primary search: Symbol with $ prefix
query_1 = f"${token_symbol}"

# Secondary search: Token name (if different from symbol)
query_2 = f'"{token_name}"'

# Combined query (if API supports OR logic)
final_query = f"{query_1} OR {query_2}"

# Alternative: Search both separately and combine results
```

### Time Window Considerations
- **Token Age**: Token created recently (within WAIT_TIME_SECONDS = 120s)
- **Search Window**: Search last 4 hours to catch early mentions
- **Rationale**: Real projects get mentioned quickly after launch

## Error Handling & Fallbacks

### API Unavailable
- **Behavior**: REJECT token (fail-safe)
- **Rationale**: Better to skip than buy without verification

### Rate Limiting
- **Behavior**: Add delay, retry with exponential backoff
- **Fallback**: If persistent, log and REJECT

### No Results Found
- **Behavior**: REJECT (no mentions = no community interest)
- **Exception**: Could allow bypass if `MIN_TWITTER_MENTIONS=0` (disabled)

### Malformed Response
- **Behavior**: Log error, REJECT for safety

## Testing Strategy

### 1. Unit Test Twitter Client
- Test API response parsing
- Test metric calculation
- Test error handling

### 2. Integration Test with Known Tokens
- Test with tokens that have high Twitter activity
- Test with tokens that have low/no Twitter activity
- Verify filters work correctly

### 3. End-to-End Test
- Run SCENARIO=2 with Twitter filter enabled
- Verify tokens are correctly filtered/rejected
- Monitor API usage and latency

## Configuration Recommendations

### Initial Settings (Conservative)
```env
# Twitter Kaito API
TWITTER_KAITO_API_KEY=your_key_here

# Twitter Popularity Filters
TWITTER_ENABLE_POPULARITY_FILTER=true
MIN_TWITTER_MENTIONS=5
MIN_TOTAL_LIKES=20
MIN_TOTAL_RETWEETS=5
TWITTER_SEARCH_HOURS_BACK=4
```

### Aggressive Settings (Higher Quality)
```env
MIN_TWITTER_MENTIONS=10
MIN_TOTAL_LIKES=50
MIN_TOTAL_RETWEETS=15
```

### Lenient Settings (More Trades)
```env
MIN_TWITTER_MENTIONS=3
MIN_TOTAL_LIKES=10
MIN_TOTAL_RETWEETS=3
```

## Performance Considerations

### Latency Impact
- **Twitter API Call**: ~500-1000ms
- **Total Delay**: Adds ~1-2 seconds to processing time
- **Acceptable**: Since we're already waiting 120s, 1-2s is negligible

### API Rate Limits
- **Check Twitter Kaito docs** for rate limits
- **Implement caching** if possible (cache results for same token)
- **Add delays** between API calls if needed

### Cost Considerations
- **Monitor API usage** to track costs
- **Optimize queries** to minimize API calls
- **Consider caching** popular searches

## Future Enhancements

1. **Sentiment Analysis**: Analyze tweet sentiment (positive vs negative)
2. **Influencer Detection**: Weight mentions by follower count
3. **Trending Detection**: Check if token is trending
4. **Community Health**: Analyze reply threads for community engagement
5. **Historical Comparison**: Compare current metrics to similar tokens

## Implementation Checklist

- [ ] 1. Add `TWITTER_KAITO_API_KEY` to `.env`
- [ ] 2. Test Twitter Kaito API endpoints to understand response structure
- [ ] 3. Create `twitter_kaito_client.py` with search functionality
- [ ] 4. Add Twitter filter configs to `config.py`
- [ ] 5. Update `dexscreener_worker.py` to include Twitter popularity check
- [ ] 6. Add error handling and fallback logic
- [ ] 7. Test with real tokens (high and low engagement)
- [ ] 8. Tune threshold values based on test results
- [ ] 9. Document configuration options in README
- [ ] 10. Monitor performance and adjust as needed

## Questions to Answer During Implementation

1. **Search Query Format**: What's the exact query format for Twitter Kaito API?
2. **Response Structure**: What fields are returned in the API response?
3. **Authentication**: How is authentication handled? (Bearer token, API key in header, etc.)
4. **Rate Limits**: What are the rate limits and how to handle them?
5. **Time Range**: How to specify time range for searches?
6. **Pagination**: How to handle pagination for large result sets?
7. **Error Codes**: What error codes to expect and how to handle them?

