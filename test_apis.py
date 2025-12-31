#!/usr/bin/env python3
"""Test script for Moralis and DexScreener APIs with a specific token address."""

import requests
import json
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Test token address
TEST_TOKEN = "4PZr9qHPRMMFxEVmGg4iCzonQ14zZd7iqA4YkfkDpump"

# Moralis API configuration
MORALIS_API_KEY = os.getenv("MORALIS_API_KEY", "")
MORALIS_BASE_URL = "https://solana-gateway.moralis.io"
MORALIS_DISCOVERY_BASE_URL = "https://deep-index.moralis.io/api/v2.2/discovery"

# DexScreener API configuration
DEXSCREENER_BASE_URL = "https://api.dexscreener.com/latest/dex/tokens"


def test_moralis_api():
    """Test Moralis API with different endpoint formats."""
    print("\n" + "="*80)
    print("🔍 TESTING MORALIS API")
    print("="*80)
    print(f"Token Address: {TEST_TOKEN}")
    print(f"API Key: {'✅ Set' if MORALIS_API_KEY else '❌ Not set'}")
    print()
    
    if not MORALIS_API_KEY:
        print("⚠️  Moralis API key not configured. Skipping Moralis test.")
        return None
    
    # Try different endpoint formats
    endpoints = [
        # Discovery API (Premium) - This is the one that returns security_score, holders_change, etc.
        f"{MORALIS_DISCOVERY_BASE_URL}/token?chain=solana&token_address={TEST_TOKEN}",
        # Gateway API (Metadata only)
        f"{MORALIS_BASE_URL}/token/mainnet/{TEST_TOKEN}/metadata",
        f"{MORALIS_BASE_URL}/token/{TEST_TOKEN}/metadata",
    ]
    
    headers = {
        "X-API-Key": MORALIS_API_KEY,
        "Accept": "application/json"
    }
    
    for i, url in enumerate(endpoints, 1):
        print(f"\n[Endpoint {i}] {url}")
        print("-" * 80)
        try:
            response = requests.get(url, headers=headers, timeout=10)
            print(f"Status Code: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print("\n✅ SUCCESS - Full Response:")
                print(json.dumps(data, indent=2))
                
                # Extract key fields
                print("\n📊 Extracted Fields:")
                print(f"  security_score: {data.get('security_score', 'NOT FOUND')}")
                print(f"  links: {data.get('links', 'NOT FOUND')}")
                print(f"  holders_change: {data.get('holders_change', 'NOT FOUND')}")
                print(f"  experienced_net_buyers_change: {data.get('experienced_net_buyers_change', 'NOT FOUND')}")
                
                return data
            else:
                print(f"❌ Error: {response.status_code}")
                try:
                    error_data = response.json()
                    print(json.dumps(error_data, indent=2))
                except:
                    print(response.text)
        except requests.exceptions.RequestException as e:
            print(f"❌ Request Exception: {e}")
        except Exception as e:
            print(f"❌ Error: {e}")
            import traceback
            traceback.print_exc()
    
    return None


def test_dexscreener_api():
    """Test DexScreener API."""
    print("\n" + "="*80)
    print("🔍 TESTING DEXSCREENER API")
    print("="*80)
    print(f"Token Address: {TEST_TOKEN}")
    print()
    
    url = f"{DEXSCREENER_BASE_URL}/{TEST_TOKEN}"
    print(f"URL: {url}")
    print("-" * 80)
    
    try:
        response = requests.get(url, timeout=10)
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("\n✅ SUCCESS - Full Response:")
            print(json.dumps(data, indent=2))
            
            # Extract key fields
            print("\n📊 Extracted Fields:")
            pairs = data.get("pairs", [])
            print(f"  pairs count: {len(pairs)}")
            
            if pairs:
                first_pair = pairs[0]
                print(f"\n  First Pair:")
                print(f"    pairAddress: {first_pair.get('pairAddress', 'NOT FOUND')}")
                print(f"    baseToken.symbol: {first_pair.get('baseToken', {}).get('symbol', 'NOT FOUND')}")
                print(f"    baseToken.name: {first_pair.get('baseToken', {}).get('name', 'NOT FOUND')}")
                
                # Check for info field
                info = first_pair.get("info")
                if info:
                    print(f"\n    info field exists: True")
                    print(f"    info.websites: {info.get('websites', 'NOT FOUND')}")
                    print(f"    info.socials: {info.get('socials', 'NOT FOUND')}")
                else:
                    print(f"\n    info field: NOT FOUND")
            
            return data
        else:
            print(f"❌ Error: {response.status_code}")
            try:
                error_data = response.json()
                print(json.dumps(error_data, indent=2))
            except:
                print(response.text)
    except requests.exceptions.RequestException as e:
        print(f"❌ Request Exception: {e}")
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
    
    return None


if __name__ == "__main__":
    print("\n" + "="*80)
    print("🧪 API TESTING SCRIPT")
    print("="*80)
    
    moralis_result = test_moralis_api()
    dexscreener_result = test_dexscreener_api()
    
    print("\n" + "="*80)
    print("📋 SUMMARY")
    print("="*80)
    print(f"Moralis API: {'✅ Success' if moralis_result else '❌ Failed/Not tested'}")
    print(f"DexScreener API: {'✅ Success' if dexscreener_result else '❌ Failed/Not tested'}")
    print()

