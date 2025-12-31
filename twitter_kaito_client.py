"""Twitter Kaito API client for searching tweets by contract address."""
import requests
from typing import Optional, Dict, List
from datetime import datetime, timedelta
from config import Config


class TwitterKaitoClient:
    """Client for interacting with Twitter Kaito API to search tweets."""
    
    BASE_URL = "https://api.twitterapi.io"
    
    @staticmethod
    def search_tweets_by_contract(contract_address: str, hours_back: int = 24) -> Optional[Dict]:
        """
        Search Twitter for tweets mentioning a token contract address.
        
        Args:
            contract_address: Solana token contract/mint address
            hours_back: Number of hours to filter tweets (default: 24)
        
        Returns:
            Dictionary containing:
            - success: bool
            - total_tweets: int (total tweets found)
            - recent_tweets_count: int (tweets within time window)
            - metrics: Dict with engagement metrics
            - tweets: List of tweet dictionaries (limited to recent ones)
            Or None if API call fails
        """
        if not Config.TWITTER_KAITO_API_KEY:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ⚠️  Twitter Kaito API key not configured")
            return None
        
        url = f"{TwitterKaitoClient.BASE_URL}/twitter/tweet/advanced_search"
        headers = {
            "x-api-key": Config.TWITTER_KAITO_API_KEY,
            "Content-Type": "application/json"
        }
        
        params = {
            "queryType": "Latest",
            "query": contract_address,  # Search by contract address directly
            "pageSize": 50  # Get up to 50 results
        }
        
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"[{timestamp}] 🔍 Searching Twitter for contract: {contract_address[:8]}...")
        
        try:
            response = requests.get(url, headers=headers, params=params, timeout=15)
            
            if response.status_code != 200:
                timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                print(f"[{timestamp}] ⚠️  Twitter Kaito API error: {response.status_code}")
                if response.status_code == 401:
                    print(f"[{timestamp}]    Invalid API key")
                return None
            
            data = response.json()
            tweets = data.get("tweets", [])
            
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] 📊 Twitter Search: Found {len(tweets)} total tweets")
            
            if len(tweets) == 0:
                timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                print(f"[{timestamp}] ℹ️  No tweets found for this contract address")
                return {
                    "success": True,
                    "total_tweets": 0,
                    "recent_tweets_count": 0,
                    "metrics": {
                        "total_mentions": 0,
                        "total_engagement": 0,
                        "unique_authors": 0,
                        "verified_mentions": 0,
                        "average_engagement": 0,
                        "engagement_velocity": 0
                    },
                    "tweets": []
                }
            
            # Filter recent tweets
            cutoff_time = datetime.now() - timedelta(hours=hours_back)
            recent_tweets = []
            
            for tweet in tweets:
                try:
                    tweet_time = datetime.strptime(
                        tweet["createdAt"],
                        "%a %b %d %H:%M:%S %z %Y"
                    )
                    tweet_time_naive = tweet_time.replace(tzinfo=None)
                    cutoff_naive = cutoff_time.replace(tzinfo=None)
                    
                    if tweet_time_naive >= cutoff_naive:
                        recent_tweets.append(tweet)
                except Exception:
                    # If time parsing fails, include tweet anyway
                    recent_tweets.append(tweet)
            
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] 📊 Recent tweets (last {hours_back}h): {len(recent_tweets)}")
            
            # If no recent tweets, use all tweets for analysis
            if len(recent_tweets) == 0 and len(tweets) > 0:
                timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                print(f"[{timestamp}] ⚠️  No recent tweets, using all {len(tweets)} tweets for analysis")
                recent_tweets = tweets
            
            # Calculate metrics
            metrics = TwitterKaitoClient._calculate_metrics(recent_tweets, hours_back)
            
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] 📈 Twitter Metrics:")
            print(f"[{timestamp}]    Mentions: {metrics['total_mentions']}")
            print(f"[{timestamp}]    Engagement: {metrics['total_engagement']}")
            print(f"[{timestamp}]    Unique Authors: {metrics['unique_authors']}")
            print(f"[{timestamp}]    Verified: {metrics['verified_mentions']}")
            print(f"[{timestamp}]    Velocity: {metrics['engagement_velocity']:.2f} mentions/hour")
            
            return {
                "success": True,
                "total_tweets": len(tweets),
                "recent_tweets_count": len(recent_tweets),
                "metrics": metrics,
                "tweets": recent_tweets[:20]  # Return up to 20 tweets for Groq analysis
            }
        
        except requests.exceptions.Timeout:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ⚠️  Twitter Kaito API timeout")
            return None
        except requests.exceptions.RequestException as e:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ⚠️  Twitter Kaito API error: {e}")
            return None
        except Exception as e:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ⚠️  Error in Twitter search: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    @staticmethod
    def _calculate_metrics(tweets: List[Dict], hours_window: int = 24) -> Dict:
        """Calculate engagement metrics from tweets."""
        if not tweets:
            return {
                "total_mentions": 0,
                "total_engagement": 0,
                "unique_authors": 0,
                "verified_mentions": 0,
                "average_engagement": 0,
                "engagement_velocity": 0
            }
        
        total_likes = sum(t.get("likeCount", 0) for t in tweets)
        total_retweets = sum(t.get("retweetCount", 0) for t in tweets)
        total_replies = sum(t.get("replyCount", 0) for t in tweets)
        total_engagement = total_likes + total_retweets + total_replies
        
        unique_authors = len(set(t.get("author", {}).get("userName", "") for t in tweets))
        verified_mentions = sum(1 for t in tweets if t.get("author", {}).get("isVerified", False))
        
        average_engagement = total_engagement / len(tweets) if tweets else 0
        engagement_velocity = len(tweets) / hours_window if hours_window > 0 else 0
        
        return {
            "total_mentions": len(tweets),
            "total_engagement": total_engagement,
            "unique_authors": unique_authors,
            "verified_mentions": verified_mentions,
            "average_engagement": average_engagement,
            "engagement_velocity": engagement_velocity
        }

