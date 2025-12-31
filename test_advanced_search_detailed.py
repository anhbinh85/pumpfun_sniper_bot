#!/usr/bin/env python3
"""
Detailed test of Advanced Search endpoint to understand tweet structure.
"""

import requests
import json
import os
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("TWITTER_KAITO_API_KEY", "")
BASE_URL = "https://api.twitterapi.io"

def test_advanced_search_detailed(query: str = "$SOL"):
    """Test Advanced Search with detailed output."""
    url = f"{BASE_URL}/twitter/tweet/advanced_search"
    
    headers = {
        "x-api-key": API_KEY,
        "Content-Type": "application/json"
    }
    
    params = {
        "queryType": "Latest",
        "query": query,
        "pageSize": 5  # Limit to 5 tweets for testing
    }
    
    print(f"\n{'='*80}")
    print(f"ADVANCED SEARCH - DETAILED TEST")
    print(f"{'='*80}")
    print(f"Query: {query}")
    print(f"URL: {url}")
    print(f"Params: {params}")
    print()
    
    try:
        response = requests.get(url, headers=headers, params=params, timeout=15)
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            
            print(f"\n{'='*80}")
            print("TOP-LEVEL KEYS")
            print(f"{'='*80}")
            print(json.dumps(list(data.keys()), indent=2))
            
            if "tweets" in data and len(data["tweets"]) > 0:
                print(f"\n{'='*80}")
                print(f"FIRST TWEET STRUCTURE (out of {len(data['tweets'])} tweets)")
                print(f"{'='*80}")
                first_tweet = data["tweets"][0]
                print(json.dumps(first_tweet, indent=2)[:5000])  # First 5000 chars
                
                print(f"\n{'='*80}")
                print("TWEET KEYS")
                print(f"{'='*80}")
                print(json.dumps(list(first_tweet.keys()), indent=2))
                
                # Extract engagement metrics
                print(f"\n{'='*80}")
                print("ENGAGEMENT METRICS (if available)")
                print(f"{'='*80}")
                engagement_keys = ['like_count', 'retweet_count', 'reply_count', 'quote_count', 
                                  'likes', 'retweets', 'replies', 'quotes', 'favorite_count']
                for key in engagement_keys:
                    if key in first_tweet:
                        print(f"  {key}: {first_tweet[key]}")
                
                # User info
                print(f"\n{'='*80}")
                print("USER INFO (if available)")
                print(f"{'='*80}")
                user_keys = ['user', 'author', 'username', 'screen_name', 'followers_count']
                for key in user_keys:
                    if key in first_tweet:
                        if isinstance(first_tweet[key], dict):
                            print(f"  {key}: {json.dumps(first_tweet[key], indent=4)[:500]}")
                        else:
                            print(f"  {key}: {first_tweet[key]}")
            
            print(f"\n{'='*80}")
            print("FULL RESPONSE (truncated to 8000 chars)")
            print(f"{'='*80}")
            print(json.dumps(data, indent=2)[:8000])
            
        else:
            print(f"\nError: {response.status_code}")
            print(response.text[:1000])
    
    except Exception as e:
        print(f"\nException: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    if not API_KEY:
        print("⚠️  ERROR: TWITTER_KAITO_API_KEY not found in .env")
        exit(1)
    
    # Test with different queries
    test_advanced_search_detailed("$SOL")
    print("\n\n")
    test_advanced_search_detailed("BONK")

