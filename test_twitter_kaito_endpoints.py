#!/usr/bin/env python3
"""
Comprehensive test script for Twitter Kaito API endpoints.
Tests all available endpoints to understand response structures.
"""

import requests
import json
import os
import time
from datetime import datetime
from typing import Dict, Optional, List
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("TWITTER_KAITO_API_KEY", "")
BASE_URL = "https://api.twitterapi.io"

# Test results storage
test_results = {
    "timestamp": datetime.now().isoformat(),
    "api_key_present": bool(API_KEY),
    "endpoints_tested": [],
    "errors": []
}


def print_section(title: str):
    """Print a formatted section header."""
    print("\n" + "="*80)
    print(f"  {title}")
    print("="*80)


def test_endpoint(
    name: str,
    method: str,
    endpoint: str,
    params: Optional[Dict] = None,
    headers: Optional[Dict] = None,
    data: Optional[Dict] = None
) -> Dict:
    """
    Test a single API endpoint and return results.
    
    Args:
        name: Human-readable name for the endpoint
        method: HTTP method (GET, POST, etc.)
        endpoint: API endpoint path (e.g., "/twitter/tweet/advanced_search")
        params: Query parameters
        headers: HTTP headers
        data: Request body data (for POST requests)
    
    Returns:
        Dictionary with test results
    """
    url = f"{BASE_URL}{endpoint}"
    
    default_headers = {
        "Content-Type": "application/json"
    }
    if API_KEY:
        default_headers["x-api-key"] = API_KEY  # Twitter Kaito uses x-api-key header
    
    if headers:
        default_headers.update(headers)
    
    result = {
        "name": name,
        "method": method,
        "endpoint": endpoint,
        "url": url,
        "status_code": None,
        "success": False,
        "response_structure": None,
        "error": None,
        "sample_data": None
    }
    
    try:
        print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Testing: {name}")
        print(f"  Method: {method}")
        print(f"  Endpoint: {endpoint}")
        if params:
            print(f"  Params: {params}")
        
        if method.upper() == "GET":
            response = requests.get(url, headers=default_headers, params=params, timeout=15)
        elif method.upper() == "POST":
            response = requests.post(url, headers=default_headers, params=params, json=data, timeout=15)
        else:
            result["error"] = f"Unsupported method: {method}"
            return result
        
        result["status_code"] = response.status_code
        print(f"  Status Code: {response.status_code}")
        
        # Try to parse JSON response
        try:
            response_data = response.json()
            result["success"] = True
            result["response_structure"] = _extract_structure(response_data)
            
            # Store sample data (limited size)
            sample_str = json.dumps(response_data, indent=2)
            if len(sample_str) > 2000:
                result["sample_data"] = sample_str[:2000] + "\n... (truncated)"
            else:
                result["sample_data"] = sample_str
            
            print(f"  ✅ Success - Response structure analyzed")
            print(f"  Response keys: {list(response_data.keys()) if isinstance(response_data, dict) else 'Not a dict'}")
            
        except json.JSONDecodeError:
            result["error"] = "Response is not valid JSON"
            result["sample_data"] = response.text[:500]
            print(f"  ⚠️  Response is not JSON: {response.text[:200]}")
        
        if response.status_code != 200:
            result["error"] = f"HTTP {response.status_code}: {response.text[:200]}"
            print(f"  ❌ Error: {result['error']}")
    
    except requests.exceptions.Timeout:
        result["error"] = "Request timeout"
        print(f"  ⏱️  Timeout")
    except requests.exceptions.RequestException as e:
        result["error"] = str(e)
        print(f"  ❌ Exception: {e}")
    except Exception as e:
        result["error"] = f"Unexpected error: {str(e)}"
        print(f"  ❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
    
    # Add delay to avoid rate limiting
    time.sleep(1)
    
    return result


def _extract_structure(data, max_depth=3, current_depth=0) -> Dict:
    """
    Extract the structure of a JSON response recursively.
    
    Returns a simplified structure showing keys and types.
    """
    if current_depth >= max_depth:
        return "... (max depth reached)"
    
    if isinstance(data, dict):
        structure = {}
        for key, value in data.items():
            if isinstance(value, dict):
                structure[key] = _extract_structure(value, max_depth, current_depth + 1)
            elif isinstance(value, list) and len(value) > 0:
                structure[key] = [
                    _extract_structure(value[0], max_depth, current_depth + 1) if isinstance(value[0], (dict, list)) else type(value[0]).__name__
                ]
            else:
                structure[key] = type(value).__name__
        return structure
    elif isinstance(data, list) and len(data) > 0:
        return [_extract_structure(data[0], max_depth, current_depth + 1)]
    else:
        return type(data).__name__


def test_search_endpoints():
    """Test tweet search related endpoints."""
    print_section("SEARCH ENDPOINTS")
    
    results = []
    
    # 1. Advanced Search
    results.append(test_endpoint(
        name="Advanced Search",
        method="GET",
        endpoint="/twitter/tweet/advanced_search",
        params={
            "queryType": "Latest",
            "query": "$SOL"  # Test with a known token
        }
    ))
    
    # 2. Search Tweets From All Community
    results.append(test_endpoint(
        name="Search Tweets From All Community",
        method="GET",
        endpoint="/twitter/community/tweet/search_from_all_community",
        params={
            "query": "crypto"
        }
    ))
    
    return results


def test_tweet_endpoints():
    """Test tweet detail and engagement endpoints."""
    print_section("TWEET ENDPOINTS")
    
    results = []
    
    # Note: These require a tweet ID, so we'll use a placeholder or skip if needed
    # For testing, we'll try with a known tweet ID if available, otherwise document the requirement
    
    # 3. Get Tweets by IDs
    results.append(test_endpoint(
        name="Get Tweets by IDs",
        method="GET",
        endpoint="/twitter/tweet/get_tweets_by_ids",
        params={
            "tweetIds": "1234567890"  # Placeholder ID
        }
    ))
    
    # 4. Get Tweet Replies
    results.append(test_endpoint(
        name="Get Tweet Replies",
        method="GET",
        endpoint="/twitter/tweet/get_replies",
        params={
            "tweetId": "1234567890"  # Placeholder ID
        }
    ))
    
    # 5. Get Tweet Retweeters
    results.append(test_endpoint(
        name="Get Tweet Retweeters",
        method="GET",
        endpoint="/twitter/tweet/get_retweeters",
        params={
            "tweetId": "1234567890"  # Placeholder ID
        }
    ))
    
    # 6. Get Tweet Quotations
    results.append(test_endpoint(
        name="Get Tweet Quotations",
        method="GET",
        endpoint="/twitter/tweet/get_quotations",
        params={
            "tweetId": "1234567890"  # Placeholder ID
        }
    ))
    
    # 7. Get Tweet Thread Context
    results.append(test_endpoint(
        name="Get Tweet Thread Context",
        method="GET",
        endpoint="/twitter/tweet/get_thread_context",
        params={
            "tweetId": "1234567890"  # Placeholder ID
        }
    ))
    
    return results


def test_user_endpoints():
    """Test user-related endpoints."""
    print_section("USER ENDPOINTS")
    
    results = []
    
    # 8. Get User Info
    results.append(test_endpoint(
        name="Get User Info",
        method="GET",
        endpoint="/twitter/user/get_user_info",
        params={
            "username": "elonmusk"  # Known user for testing
        }
    ))
    
    # 9. Batch Get User Info By UserIds
    results.append(test_endpoint(
        name="Batch Get User Info By UserIds",
        method="GET",
        endpoint="/twitter/user/batch_get_user_info_by_user_ids",
        params={
            "userIds": "1234567890"  # Placeholder
        }
    ))
    
    # 10. Get User Profile About
    results.append(test_endpoint(
        name="Get User Profile About",
        method="GET",
        endpoint="/twitter/user/get_user_profile_about",
        params={
            "username": "elonmusk"
        }
    ))
    
    # 11. Get User Last Tweets
    results.append(test_endpoint(
        name="Get User Last Tweets",
        method="GET",
        endpoint="/twitter/user/get_user_last_tweets",
        params={
            "username": "elonmusk",
            "pageSize": 10
        }
    ))
    
    # 12. Get User Followers
    results.append(test_endpoint(
        name="Get User Followers",
        method="GET",
        endpoint="/twitter/user/get_user_followers",
        params={
            "username": "elonmusk"
        }
    ))
    
    # 13. Get User Followings
    results.append(test_endpoint(
        name="Get User Followings",
        method="GET",
        endpoint="/twitter/user/get_user_followings",
        params={
            "username": "elonmusk"
        }
    ))
    
    # 14. Get User Mentions
    results.append(test_endpoint(
        name="Get User Mentions",
        method="GET",
        endpoint="/twitter/user/get_user_mentions",
        params={
            "username": "elonmusk"
        }
    ))
    
    # 15. Get User Verified Followers
    results.append(test_endpoint(
        name="Get User Verified Followers",
        method="GET",
        endpoint="/twitter/user/get_user_verified_followers",
        params={
            "username": "elonmusk"
        }
    ))
    
    # 16. Search user by keyword
    results.append(test_endpoint(
        name="Search User by Keyword",
        method="GET",
        endpoint="/twitter/user/search_user_by_keyword",
        params={
            "keyword": "crypto"
        }
    ))
    
    return results


def test_community_endpoints():
    """Test community-related endpoints."""
    print_section("COMMUNITY ENDPOINTS")
    
    results = []
    
    # 17. Get Community Info By Id
    results.append(test_endpoint(
        name="Get Community Info By Id",
        method="GET",
        endpoint="/twitter/community/get_community_info_by_id",
        params={
            "communityId": "1234567890"  # Placeholder
        }
    ))
    
    # 18. Get Community Tweets
    results.append(test_endpoint(
        name="Get Community Tweets",
        method="GET",
        endpoint="/twitter/community/get_community_tweets",
        params={
            "communityId": "1234567890"  # Placeholder
        }
    ))
    
    # 19. Get Community Members
    results.append(test_endpoint(
        name="Get Community Members",
        method="GET",
        endpoint="/twitter/community/get_community_members",
        params={
            "communityId": "1234567890"  # Placeholder
        }
    ))
    
    # 20. Get Community Moderators
    results.append(test_endpoint(
        name="Get Community Moderators",
        method="GET",
        endpoint="/twitter/community/get_community_moderators",
        params={
            "communityId": "1234567890"  # Placeholder
        }
    ))
    
    return results


def test_other_endpoints():
    """Test other miscellaneous endpoints."""
    print_section("OTHER ENDPOINTS")
    
    results = []
    
    # 21. Get Trends
    results.append(test_endpoint(
        name="Get Trends",
        method="GET",
        endpoint="/twitter/trend/get_trends",
        params={
            "woeid": "1"  # Worldwide trends
        }
    ))
    
    # 22. Get Space Detail
    results.append(test_endpoint(
        name="Get Space Detail",
        method="GET",
        endpoint="/twitter/space/get_space_detail",
        params={
            "spaceId": "1234567890"  # Placeholder
        }
    ))
    
    # 23. Check Follow Relationship
    results.append(test_endpoint(
        name="Check Follow Relationship",
        method="GET",
        endpoint="/twitter/user/check_follow_relationship",
        params={
            "username": "elonmusk",
            "targetUsername": "twitter"
        }
    ))
    
    # 24. Get Article
    results.append(test_endpoint(
        name="Get Article",
        method="GET",
        endpoint="/twitter/article/get_article",
        params={
            "articleId": "1234567890"  # Placeholder
        }
    ))
    
    return results


def save_results(all_results: List[Dict]):
    """Save test results to a JSON file."""
    output_file = f"twitter_kaito_api_test_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    
    test_results["endpoints_tested"] = all_results
    
    # Count successes and failures
    successful = sum(1 for r in all_results if r.get("success", False))
    failed = len(all_results) - successful
    
    test_results["summary"] = {
        "total_tested": len(all_results),
        "successful": successful,
        "failed": failed,
        "success_rate": f"{(successful/len(all_results)*100):.1f}%" if all_results else "0%"
    }
    
    with open(output_file, 'w') as f:
        json.dump(test_results, f, indent=2)
    
    print_section("RESULTS SAVED")
    print(f"Results saved to: {output_file}")
    print(f"\nSummary:")
    print(f"  Total tested: {test_results['summary']['total_tested']}")
    print(f"  Successful: {test_results['summary']['successful']}")
    print(f"  Failed: {test_results['summary']['failed']}")
    print(f"  Success rate: {test_results['summary']['success_rate']}")
    
    return output_file


def print_summary(all_results: List[Dict]):
    """Print a summary of test results."""
    print_section("TEST SUMMARY")
    
    successful = [r for r in all_results if r.get("success", False)]
    failed = [r for r in all_results if not r.get("success", False)]
    
    print("\n✅ Successful Endpoints:")
    for result in successful:
        print(f"  - {result['name']} ({result['method']} {result['endpoint']})")
        if result.get('response_structure'):
            keys = list(result['response_structure'].keys()) if isinstance(result['response_structure'], dict) else []
            if keys:
                print(f"    Keys: {', '.join(keys[:10])}{'...' if len(keys) > 10 else ''}")
    
    if failed:
        print("\n❌ Failed Endpoints:")
        for result in failed:
            print(f"  - {result['name']} ({result['method']} {result['endpoint']})")
            if result.get('error'):
                print(f"    Error: {result['error'][:100]}")


def main():
    """Main test execution."""
    print("="*80)
    print("  TWITTER KAITO API COMPREHENSIVE ENDPOINT TEST")
    print("="*80)
    print(f"\nTimestamp: {datetime.now().isoformat()}")
    print(f"API Key Present: {'Yes' if API_KEY else 'No (tests may fail)'}")
    print(f"Base URL: {BASE_URL}")
    
    if not API_KEY:
        print("\n⚠️  WARNING: TWITTER_KAITO_API_KEY not found in .env")
        print("Some endpoints may require authentication and will fail.")
        response = input("\nContinue anyway? (y/n): ")
        if response.lower() != 'y':
            print("Exiting...")
            return
    
    all_results = []
    
    try:
        # Test all endpoint categories
        all_results.extend(test_search_endpoints())
        all_results.extend(test_tweet_endpoints())
        all_results.extend(test_user_endpoints())
        all_results.extend(test_community_endpoints())
        all_results.extend(test_other_endpoints())
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Test interrupted by user")
    except Exception as e:
        print(f"\n\n❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
    
    # Save and print results
    if all_results:
        output_file = save_results(all_results)
        print_summary(all_results)
        print(f"\n✅ Full results saved to: {output_file}")
    else:
        print("\n⚠️  No results to save")


if __name__ == "__main__":
    main()

