# Twitter Kaito API Test Results Summary

## Test Date
2025-12-27

## Authentication
- **Header**: `x-api-key` (NOT `Authorization: Bearer`)
- **Location**: HTTP header
- **Example**: `headers = {"x-api-key": "your_api_key_here"}`

## Test Results Overview

### ✅ Successful Endpoints (11 working)

1. **Advanced Search** ✅ **PRIMARY ENDPOINT FOR OUR USE CASE**
   - Endpoint: `GET /twitter/tweet/advanced_search`
   - Status: Works perfectly
   - Purpose: Search for tweets by query (perfect for finding token mentions)

2. **User Endpoints** (All working):
   - Get User Info
   - Batch Get User Info By UserIds
   - Get User Profile About
   - Get User Last Tweets
   - Get User Followers
   - Get User Followings
   - Get User Mentions
   - Get User Verified Followers
   - Search User by Keyword

### ❌ Failed/Unavailable Endpoints

1. **Tweet Detail Endpoints** (404 Not Found):
   - Get Tweets by IDs
   - Get Tweet Replies
   - Get Tweet Retweeters
   - Get Tweet Quotations
   - Get Tweet Thread Context
   - **Note**: These may require valid tweet IDs or different endpoint paths

2. **Community Endpoints** (404 Not Found):
   - Get Community Info By Id
   - Get Community Tweets
   - Get Community Members
   - Get Community Moderators

3. **Other Endpoints**:
   - Search Tweets From All Community (404)
   - Get Trends (Timeout)
   - Get Space Detail (404)
   - Check Follow Relationship (500 Internal Error)
   - Get Article (404)

## Advanced Search Endpoint - Detailed Analysis

### Endpoint Details
- **URL**: `https://api.twitterapi.io/twitter/tweet/advanced_search`
- **Method**: `GET`
- **Authentication**: Required (`x-api-key` header)

### Parameters
```python
params = {
    "queryType": "Latest",  # Options: "Latest", "Top", etc.
    "query": "$TOKEN_SYMBOL",  # Search query (e.g., "$BONK" or "BONK Token")
    "pageSize": 20  # Optional: Number of results per page (default appears to be 20)
}
```

### Response Structure
```json
{
    "tweets": [
        {
            "id": "string",
            "text": "string",
            "createdAt": "Sat Dec 27 15:03:37 +0000 2025",
            "retweetCount": 0,
            "replyCount": 0,
            "likeCount": 0,
            "quoteCount": 0,
            "viewCount": 0,
            "bookmarkCount": 0,
            "author": {
                "userName": "string",
                "name": "string",
                "followers": 0,
                "following": 0,
                "isVerified": false,
                "isBlueVerified": false
            }
        }
    ],
    "has_next_page": true,
    "next_cursor": "string"
}
```

### Key Metrics Available Per Tweet

**Engagement Metrics**:
- `retweetCount`: Number of retweets
- `replyCount`: Number of replies
- `likeCount`: Number of likes
- `quoteCount`: Number of quote tweets
- `viewCount`: Number of views
- `bookmarkCount`: Number of bookmarks

**Author Metrics**:
- `author.followers`: Follower count (useful for weighting engagement)
- `author.isVerified`: Verified account status
- `author.isBlueVerified`: Blue checkmark status

**Time Filtering**:
- `createdAt`: Tweet timestamp (can filter by time window)

## Recommended Implementation Strategy

### For Token Popularity Filtering

**Use Case**: Find tweets mentioning a token to measure community engagement

**Query Strategy**:
```python
# Option 1: Search by symbol (e.g., "$BONK")
query = f"${token_symbol}"

# Option 2: Search by name (e.g., "Bonk Token")
query = f'"{token_name}"'

# Option 3: Combined (if API supports OR)
query = f"${token_symbol} OR \"{token_name}\""

# Option 4: Search separately and combine results
```

**Metric Calculation**:
```python
def calculate_popularity_metrics(tweets):
    return {
        "total_tweets": len(tweets),
        "total_likes": sum(t.get("likeCount", 0) for t in tweets),
        "total_retweets": sum(t.get("retweetCount", 0) for t in tweets),
        "total_replies": sum(t.get("replyCount", 0) for t in tweets),
        "total_views": sum(t.get("viewCount", 0) for t in tweets),
        "unique_authors": len(set(t["author"]["userName"] for t in tweets)),
        "total_followers": sum(t["author"].get("followers", 0) for t in tweets),
        "verified_mentions": sum(1 for t in tweets if t["author"].get("isVerified", False)),
        "average_engagement": sum(
            t.get("likeCount", 0) + t.get("retweetCount", 0) 
            for t in tweets
        ) / len(tweets) if tweets else 0
    }
```

**Time Filtering**:
```python
from datetime import datetime, timedelta

def filter_recent_tweets(tweets, hours_back=4):
    """Filter tweets to only include those within the last N hours."""
    cutoff_time = datetime.now() - timedelta(hours=hours_back)
    recent_tweets = []
    
    for tweet in tweets:
        tweet_time = datetime.strptime(
            tweet["createdAt"], 
            "%a %b %d %H:%M:%S %z %Y"
        )
        if tweet_time >= cutoff_time:
            recent_tweets.append(tweet)
    
    return recent_tweets
```

## Example Usage for Token Filtering

```python
import requests
from datetime import datetime, timedelta

API_KEY = "your_key"
BASE_URL = "https://api.twitterapi.io"

def search_token_mentions(token_symbol: str, token_name: str, hours_back: int = 4):
    """Search for recent tweets mentioning a token."""
    url = f"{BASE_URL}/twitter/tweet/advanced_search"
    headers = {"x-api-key": API_KEY}
    
    # Search by symbol
    params = {
        "queryType": "Latest",
        "query": f"${token_symbol}",
        "pageSize": 20
    }
    
    response = requests.get(url, headers=headers, params=params)
    
    if response.status_code != 200:
        return None
    
    data = response.json()
    tweets = data.get("tweets", [])
    
    # Filter by time (only recent tweets)
    cutoff_time = datetime.now() - timedelta(hours=hours_back)
    recent_tweets = [
        t for t in tweets 
        if datetime.strptime(t["createdAt"], "%a %b %d %H:%M:%S %z %Y") >= cutoff_time
    ]
    
    # Calculate metrics
    metrics = {
        "total_tweets": len(recent_tweets),
        "total_likes": sum(t.get("likeCount", 0) for t in recent_tweets),
        "total_retweets": sum(t.get("retweetCount", 0) for t in recent_tweets),
        "total_replies": sum(t.get("replyCount", 0) for t in recent_tweets),
        "unique_authors": len(set(t["author"]["userName"] for t in recent_tweets))
    }
    
    return metrics

# Example usage
metrics = search_token_mentions("BONK", "Bonk Token", hours_back=4)
print(f"Tweets: {metrics['total_tweets']}")
print(f"Likes: {metrics['total_likes']}")
print(f"Retweets: {metrics['total_retweets']}")
```

## Filter Threshold Recommendations

Based on the test results, here are recommended threshold values:

### Conservative (Stricter Filter)
```env
MIN_TWITTER_MENTIONS=10
MIN_TOTAL_LIKES=50
MIN_TOTAL_RETWEETS=15
MIN_TOTAL_REPLIES=5
```

### Moderate (Balanced)
```env
MIN_TWITTER_MENTIONS=5
MIN_TOTAL_LIKES=20
MIN_TOTAL_RETWEETS=5
MIN_TOTAL_REPLIES=2
```

### Aggressive (More Trades)
```env
MIN_TWITTER_MENTIONS=3
MIN_TOTAL_LIKES=10
MIN_TOTAL_RETWEETS=3
MIN_TOTAL_REPLIES=1
```

## Error Handling

1. **401 Unauthorized**: API key missing or invalid
2. **404 Not Found**: Endpoint doesn't exist or requires different parameters
3. **500 Internal Error**: Server error, retry with backoff
4. **Timeout**: Request took too long, increase timeout or retry
5. **Rate Limiting**: Add delays between requests (1-2 seconds recommended)

## Rate Limiting Considerations

- Add 1-2 second delay between API calls
- Consider caching results for same token (avoid duplicate searches)
- Monitor API usage to track costs
- Implement exponential backoff for retries

## Next Steps for Implementation

1. ✅ API endpoint structure understood
2. ✅ Response format documented
3. ✅ Authentication method confirmed
4. ⏭️ Create `twitter_kaito_client.py` with search functionality
5. ⏭️ Integrate into `dexscreener_worker.py`
6. ⏭️ Add configuration options to `config.py`
7. ⏭️ Test with real tokens
8. ⏭️ Tune threshold values based on results

