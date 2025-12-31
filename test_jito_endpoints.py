"""Test script to find the best Jito Block Engine endpoint."""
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


def test_endpoint(endpoint: Dict, test_bundle: List[str]) -> Tuple[bool, float, str]:
    """
    Test a single endpoint.
    
    Returns:
        (success, response_time_ms, error_message)
    """
    url = endpoint["url"]
    name = endpoint["name"]
    
    payload = {
        "jsonrpc": "2.0",
        "id": str(uuid.uuid4()),
        "method": "sendBundle",
        "params": [test_bundle]
    }
    
    try:
        start_time = time.time()
        response = requests.post(url, json=payload, timeout=3)
        response_time = (time.time() - start_time) * 1000  # Convert to ms
        
        if response.status_code == 200:
            result = response.json()
            if "error" in result:
                error_msg = result.get("error", {}).get("message", str(result.get("error")))
                # If it's a transaction decode error, that's actually good - means endpoint is working
                if "could not be decoded" in error_msg.lower():
                    return True, response_time, "✅ Endpoint working (transaction decode expected)"
                return False, response_time, f"❌ {error_msg}"
            return True, response_time, "✅ Success"
        elif response.status_code == 429:
            return False, response_time, "⚠️  Rate Limited (429)"
        elif response.status_code == 400:
            error_text = response.text[:100]
            # 400 with decode error means endpoint is working, just our test bundle is invalid
            if "could not be decoded" in error_text.lower():
                return True, response_time, "✅ Endpoint working (invalid test bundle expected)"
            return False, response_time, f"❌ Bad Request: {error_text}"
        else:
            return False, response_time, f"❌ HTTP {response.status_code}: {response.text[:100]}"
            
    except requests.exceptions.Timeout:
        return False, 3000.0, "❌ Timeout (>3s)"
    except requests.exceptions.ConnectionError:
        return False, 0.0, "❌ Connection Error"
    except Exception as e:
        return False, 0.0, f"❌ {str(e)[:50]}"


def main():
    """Test all endpoints and rank them."""
    print("=" * 80)
    print("🧪 Testing Jito Block Engine Endpoints")
    print("=" * 80)
    print()
    
    # Create a dummy test bundle (invalid but will test connectivity)
    # This is a minimal valid Base64 string that will fail decode (expected)
    test_bundle = ["dGVzdA=="]  # "test" in base64 - invalid transaction but tests endpoint
    
    results = []
    
    for endpoint in JITO_ENDPOINTS:
        print(f"Testing: {endpoint['name']} ({endpoint['region']})")
        print(f"  URL: {endpoint['url']}")
        
        # Test 3 times and average
        successes = 0
        total_time = 0.0
        errors = []
        
        for i in range(3):
            success, response_time, error_msg = test_endpoint(endpoint, test_bundle)
            if success:
                successes += 1
            total_time += response_time
            if i == 0:  # Only show first error to avoid spam
                errors.append(error_msg)
            time.sleep(0.2)  # Small delay between tests
        
        avg_time = total_time / 3
        success_rate = (successes / 3) * 100
        
        result = {
            "endpoint": endpoint,
            "success_rate": success_rate,
            "avg_time": avg_time,
            "error": errors[0] if errors else "No errors",
            "score": success_rate - (avg_time / 10)  # Higher is better
        }
        results.append(result)
        
        print(f"  Result: {result['error']}")
        print(f"  Success Rate: {success_rate:.1f}% | Avg Response: {avg_time:.1f}ms")
        print()
    
    # Sort by score (success rate - response time penalty)
    results.sort(key=lambda x: x["score"], reverse=True)
    
    print("=" * 80)
    print("📊 RANKING (Best to Worst)")
    print("=" * 80)
    print()
    
    for i, result in enumerate(results, 1):
        endpoint = result["endpoint"]
        print(f"{i}. {endpoint['name']} ({endpoint['region']})")
        print(f"   URL: {endpoint['url']}")
        print(f"   Success Rate: {result['success_rate']:.1f}%")
        print(f"   Avg Response Time: {result['avg_time']:.1f}ms")
        print(f"   Status: {result['error']}")
        print(f"   Score: {result['score']:.1f}")
        print()
    
    # Recommend the best one
    best = results[0]
    print("=" * 80)
    print("✅ RECOMMENDED ENDPOINT")
    print("=" * 80)
    print(f"Name: {best['endpoint']['name']}")
    print(f"URL: {best['endpoint']['url']}")
    print(f"Region: {best['endpoint']['region']}")
    print()
    print("Add this to your .env file:")
    print(f"JITO_BLOCK_ENGINE_URL={best['endpoint']['url']}")
    print("=" * 80)


if __name__ == "__main__":
    main()

