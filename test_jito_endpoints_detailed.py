"""Detailed test script with longer delays to find the best Jito endpoint."""
import requests
import time
import uuid
from datetime import datetime
from typing import Dict, List, Tuple

# All known Jito Block Engine endpoints
JITO_ENDPOINTS = [
    {
        "name": "Amsterdam (Default)",
        "url": "https://mainnet.block-engine.jito.wtf/api/v1/bundles",
        "region": "EU"
    },
    {
        "name": "Frankfurt",
        "url": "https://frankfurt.mainnet.block-engine.jito.wtf/api/v1/bundles",
        "region": "EU"
    },
    {
        "name": "New York",
        "url": "https://ny.mainnet.block-engine.jito.wtf/api/v1/bundles",
        "region": "US"
    },
    {
        "name": "Salt Lake City",
        "url": "https://slc.mainnet.block-engine.jito.wtf/api/v1/bundles",
        "region": "US"
    },
    {
        "name": "Tokyo",
        "url": "https://tokyo.mainnet.block-engine.jito.wtf/api/v1/bundles",
        "region": "ASIA"
    },
    {
        "name": "NextBlock",
        "url": "https://api.nextblock.io/api/v1/bundle",
        "region": "US"
    }
]


def test_endpoint_detailed(endpoint: Dict, test_bundle: List[str], delay: float = 1.0) -> Dict:
    """
    Test a single endpoint with detailed metrics.
    
    Returns:
        Dictionary with test results
    """
    url = endpoint["url"]
    name = endpoint["name"]
    
    results = {
        "endpoint": endpoint,
        "success_count": 0,
        "rate_limit_count": 0,
        "error_count": 0,
        "response_times": [],
        "errors": []
    }
    
    print(f"\n🔍 Testing {name} ({endpoint['region']})...")
    print(f"   URL: {url}")
    
    for i in range(5):  # Test 5 times with delays
        payload = {
            "jsonrpc": "2.0",
            "id": str(uuid.uuid4()),
            "method": "sendBundle",
            "params": [test_bundle]
        }
        
        try:
            start_time = time.time()
            response = requests.post(url, json=payload, timeout=5)
            response_time = (time.time() - start_time) * 1000  # Convert to ms
            results["response_times"].append(response_time)
            
            if response.status_code == 200:
                result = response.json()
                if "error" in result:
                    error_msg = result.get("error", {}).get("message", str(result.get("error")))
                    # Transaction decode error means endpoint is working
                    if "could not be decoded" in error_msg.lower():
                        results["success_count"] += 1
                        print(f"   ✅ Test {i+1}/5: Endpoint working (expected decode error)")
                    else:
                        results["error_count"] += 1
                        results["errors"].append(error_msg)
                        print(f"   ❌ Test {i+1}/5: {error_msg[:50]}")
                else:
                    results["success_count"] += 1
                    print(f"   ✅ Test {i+1}/5: Success")
                    
            elif response.status_code == 429:
                results["rate_limit_count"] += 1
                print(f"   ⚠️  Test {i+1}/5: Rate Limited (429)")
            elif response.status_code == 400:
                error_text = response.text[:100]
                if "could not be decoded" in error_text.lower():
                    results["success_count"] += 1
                    print(f"   ✅ Test {i+1}/5: Endpoint working (invalid test bundle)")
                else:
                    results["error_count"] += 1
                    results["errors"].append(error_text)
                    print(f"   ❌ Test {i+1}/5: Bad Request")
            else:
                results["error_count"] += 1
                error_text = response.text[:100]
                results["errors"].append(f"HTTP {response.status_code}: {error_text}")
                print(f"   ❌ Test {i+1}/5: HTTP {response.status_code}")
                
        except requests.exceptions.Timeout:
            results["error_count"] += 1
            results["response_times"].append(5000.0)
            print(f"   ⏱️  Test {i+1}/5: Timeout")
        except requests.exceptions.ConnectionError:
            results["error_count"] += 1
            print(f"   🔌 Test {i+1}/5: Connection Error")
        except Exception as e:
            results["error_count"] += 1
            results["errors"].append(str(e))
            print(f"   ❌ Test {i+1}/5: {str(e)[:50]}")
        
        # Wait between tests to avoid rate limiting
        if i < 4:  # Don't wait after last test
            time.sleep(delay)
    
    # Calculate statistics
    if results["response_times"]:
        results["avg_response_time"] = sum(results["response_times"]) / len(results["response_times"])
        results["min_response_time"] = min(results["response_times"])
        results["max_response_time"] = max(results["response_times"])
    else:
        results["avg_response_time"] = 0
        results["min_response_time"] = 0
        results["max_response_time"] = 0
    
    results["success_rate"] = (results["success_count"] / 5) * 100
    results["rate_limit_rate"] = (results["rate_limit_count"] / 5) * 100
    
    # Calculate score: success rate - (response time penalty) - (rate limit penalty)
    results["score"] = results["success_rate"] - (results["avg_response_time"] / 20) - (results["rate_limit_rate"] / 2)
    
    return results


def main():
    """Test all endpoints with detailed analysis."""
    print("=" * 80)
    print("🧪 DETAILED Jito Block Engine Endpoint Testing")
    print("=" * 80)
    print("\n⏳ This will take about 30 seconds (5 tests per endpoint with 1s delays)...")
    print()
    
    # Create a dummy test bundle
    test_bundle = ["dGVzdA=="]  # Invalid but tests connectivity
    
    all_results = []
    
    for endpoint in JITO_ENDPOINTS:
        result = test_endpoint_detailed(endpoint, test_bundle, delay=1.0)
        all_results.append(result)
        time.sleep(0.5)  # Small delay between endpoints
    
    # Sort by score
    all_results.sort(key=lambda x: x["score"], reverse=True)
    
    print("\n" + "=" * 80)
    print("📊 DETAILED RANKING (Best to Worst)")
    print("=" * 80)
    print()
    
    for i, result in enumerate(all_results, 1):
        endpoint = result["endpoint"]
        print(f"{i}. {endpoint['name']} ({endpoint['region']})")
        print(f"   URL: {endpoint['url']}")
        print(f"   Success Rate: {result['success_rate']:.1f}% ({result['success_count']}/5)")
        print(f"   Rate Limit Rate: {result['rate_limit_rate']:.1f}% ({result['rate_limit_count']}/5)")
        print(f"   Error Rate: {(result['error_count']/5)*100:.1f}% ({result['error_count']}/5)")
        if result['avg_response_time'] > 0:
            print(f"   Response Time: {result['avg_response_time']:.1f}ms (min: {result['min_response_time']:.1f}ms, max: {result['max_response_time']:.1f}ms)")
        print(f"   Score: {result['score']:.1f}")
        if result['errors']:
            print(f"   Errors: {', '.join(set(result['errors'][:2]))}")  # Show first 2 unique errors
        print()
    
    # Recommend top 3
    print("=" * 80)
    print("✅ TOP 3 RECOMMENDED ENDPOINTS")
    print("=" * 80)
    print()
    
    for i, result in enumerate(all_results[:3], 1):
        endpoint = result["endpoint"]
        print(f"{i}. {endpoint['name']} ({endpoint['region']})")
        print(f"   JITO_BLOCK_ENGINE_URL={endpoint['url']}")
        print(f"   Success: {result['success_rate']:.1f}% | Rate Limits: {result['rate_limit_rate']:.1f}% | Avg Time: {result['avg_response_time']:.1f}ms")
        print()
    
    print("=" * 80)
    print("💡 RECOMMENDATION")
    print("=" * 80)
    best = all_results[0]
    print(f"Use: {best['endpoint']['name']}")
    print(f"URL: {best['endpoint']['url']}")
    print()
    print("Update your .env file with:")
    print(f"JITO_BLOCK_ENGINE_URL={best['endpoint']['url']}")
    print("=" * 80)


if __name__ == "__main__":
    main()

