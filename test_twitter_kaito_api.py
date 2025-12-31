#!/usr/bin/env python3
"""Test Twitter Kaito API endpoints to understand response structure."""

import requests
import json
import os
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("TWITTER_KAITO_API_KEY", "")
BASE_URL = "https://api.twitterapi.io"

def test_advanced_search():
    """Test the Advanced Search endpoint."""
    print("\n" + "="*80)
    print("TEST 1: Advanced Search Endpoint")
    print("="*80)
    
    # Test search query - looking for a token mention (example)
    query = "$SOL"  # Example search term
    url = f"{BASE_URL}/twitter/tweet/advanced_search"
    
    headers = {
        "Authorization": f"Bearer {API_KEY}" if API_KEY else "",
        "Content-Type": "application/json"
    }
    
    params = {
        "queryType": "Latest",
        "query": query
    }
    
    try:
        print(f"URL: {url}")
        print(f"Query: {query}")
        print(f"Headers: {headers if API_KEY else 'No API key (testing without auth)'}")
        print(f"Params: {params}")
        print("\nMaking request...")
        
        response = requests.get(url, headers=headers, params=params, timeout=10)
        
        print(f"Status Code: {response.status_code}")
        print(f"Response Headers: {dict(response.headers)}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"\nResponse Structure:")
            print(json.dumps(data, indent=2)[:2000])  # First 2000 chars
        else:
            print(f"Error: {response.text[:500]}")
            
    except Exception as e:
        print(f"Exception: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    if not API_KEY:
        print("⚠️  WARNING: TWITTER_KAITO_API_KEY not found in .env")
        print("Testing without authentication (may fail)")
    
    test_advanced_search()

