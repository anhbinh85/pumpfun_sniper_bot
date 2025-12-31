#!/usr/bin/env python3
"""Display tokens with links from the results JSON file."""

import json
import glob
from datetime import datetime
from typing import List, Dict


def load_latest_results() -> Optional[Dict]:
    """Load the most recent results file."""
    files = glob.glob('all_tokens_links_check_*.json')
    if not files:
        return None
    
    latest_file = sorted(files)[-1]
    print(f"📄 Loading results from: {latest_file}\n")
    
    with open(latest_file, 'r') as f:
        return json.load(f)


def display_tokens_with_links(results: Dict):
    """Display tokens that have links."""
    print("="*80)
    print("TOKENS WITH LINKS FOUND")
    print("="*80)
    print()
    
    # Tokens with BOTH website and Twitter
    if results.get('tokens_with_links'):
        print(f"{'='*80}")
        print(f"TOKENS WITH BOTH WEBSITE AND TWITTER ({len(results['tokens_with_links'])})")
        print(f"{'='*80}\n")
        
        for i, token in enumerate(results['tokens_with_links'], 1):
            print(f"{i}. Mint: {token['mint']}")
            print(f"   Name: {token['name']} ({token['symbol']})")
            print(f"   Created At: {token['created_at']}")
            print(f"   Status: {token['status']}")
            print(f"   Website: {token['websites'][0] if token['websites'] else 'N/A'}")
            print(f"   Twitter: {token['twitter'][0] if token['twitter'] else 'N/A'}")
            print()
    
    # Tokens with website only
    if results.get('tokens_with_website_only'):
        print(f"{'='*80}")
        print(f"TOKENS WITH WEBSITE ONLY ({len(results['tokens_with_website_only'])})")
        print(f"{'='*80}\n")
        
        for i, token in enumerate(results['tokens_with_website_only'], 1):
            print(f"{i}. Mint: {token['mint']}")
            print(f"   Name: {token['name']} ({token['symbol']})")
            print(f"   Created At: {token['created_at']}")
            print(f"   Status: {token['status']}")
            print(f"   Website: {token['websites'][0] if token['websites'] else 'N/A'}")
            print()
    
    # Tokens with Twitter only
    if results.get('tokens_with_twitter_only'):
        print(f"{'='*80}")
        print(f"TOKENS WITH TWITTER ONLY ({len(results['tokens_with_twitter_only'])})")
        print(f"{'='*80}\n")
        
        for i, token in enumerate(results['tokens_with_twitter_only'], 1):
            print(f"{i}. Mint: {token['mint']}")
            print(f"   Name: {token['name']} ({token['symbol']})")
            print(f"   Created At: {token['created_at']}")
            print(f"   Status: {token['status']}")
            print(f"   Twitter: {token['twitter'][0] if token['twitter'] else 'N/A'}")
            print()
    
    # Summary
    print(f"{'='*80}")
    print("SUMMARY")
    print(f"{'='*80}")
    print(f"Total Checked: {results.get('total_checked', 0)}")
    print(f"Has Both Links: {results.get('has_both_links', 0)}")
    print(f"Has Website Only: {len(results.get('tokens_with_website_only', []))}")
    print(f"Has Twitter Only: {len(results.get('tokens_with_twitter_only', []))}")
    print(f"Check Timestamp: {results.get('check_timestamp', 'N/A')}")
    print(f"{'='*80}")


if __name__ == "__main__":
    results = load_latest_results()
    
    if not results:
        print("❌ No results file found. Run check_all_tokens_links.py first.")
        exit(1)
    
    display_tokens_with_links(results)

