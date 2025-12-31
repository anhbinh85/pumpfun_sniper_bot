#!/usr/bin/env python3
"""Script to check rejected tokens with DexScreener API for website and Twitter links."""

import sqlite3
import json
import time
import requests
from datetime import datetime
from typing import List, Dict, Optional


def get_rejected_tokens(db_path: str = "sniper_bot.db", limit: Optional[int] = None) -> List[Dict]:
    """Get rejected tokens from the database."""
    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        query = """
            SELECT mint, bonding_curve, token_data_json, created_at, status
            FROM pending_tokens
            WHERE status = 'REJECTED'
            ORDER BY created_at DESC
        """
        
        if limit:
            query += f" LIMIT {limit}"
        
        cursor.execute(query)
        rows = cursor.fetchall()
        conn.close()
        
        result = []
        for row in rows:
            token_data = json.loads(row['token_data_json']) if row['token_data_json'] else {}
            result.append({
                'mint': row['mint'],
                'bonding_curve': row['bonding_curve'],
                'created_at': row['created_at'],
                'status': row['status'],
                'token_data': token_data
            })
        
        return result
    except Exception as e:
        print(f"❌ Error reading database: {e}")
        import traceback
        traceback.print_exc()
        return []


def check_dexscreener(mint_address: str) -> Dict:
    """
    Check DexScreener API for a token and return status.
    
    Returns:
        Dict with:
        - pair_found: bool
        - info_field_exists: bool
        - has_websites: bool
        - has_twitter: bool
        - websites: list
        - socials: list
        - error: str or None
    """
    url = f"https://api.dexscreener.com/latest/dex/tokens/{mint_address}"
    
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        pairs = data.get("pairs", [])
        if not pairs or len(pairs) == 0:
            return {
                "pair_found": False,
                "info_field_exists": False,
                "has_websites": False,
                "has_twitter": False,
                "websites": [],
                "socials": [],
                "error": None
            }
        
        first_pair = pairs[0]
        
        # Check if info field exists
        info = first_pair.get("info")
        info_field_exists = info is not None and isinstance(info, dict)
        
        websites = []
        socials = []
        has_websites = False
        has_twitter = False
        
        if info_field_exists:
            websites_raw = info.get("websites", [])
            socials_raw = info.get("socials", [])
            
            # Extract websites
            if isinstance(websites_raw, list):
                for item in websites_raw:
                    if isinstance(item, dict):
                        url_val = item.get("url")
                        if url_val:
                            websites.append(url_val)
                    elif isinstance(item, str):
                        websites.append(item)
            
            # Extract socials
            if isinstance(socials_raw, list):
                for item in socials_raw:
                    if isinstance(item, dict):
                        social_type = item.get("type", "").lower()
                        social_url = item.get("url", "")
                        socials.append({
                            "type": social_type,
                            "url": social_url
                        })
                        
                        # Check for Twitter
                        if social_type == "twitter" or "twitter.com" in social_url.lower() or "x.com" in social_url.lower():
                            has_twitter = True
                    elif isinstance(item, str):
                        socials.append({
                            "type": "unknown",
                            "url": item
                        })
                        if "twitter.com" in item.lower() or "x.com" in item.lower():
                            has_twitter = True
            
            has_websites = len(websites) > 0
        
        return {
            "pair_found": True,
            "info_field_exists": info_field_exists,
            "has_websites": has_websites,
            "has_twitter": has_twitter,
            "websites": websites,
            "socials": socials,
            "error": None
        }
        
    except requests.exceptions.RequestException as e:
        return {
            "pair_found": False,
            "info_field_exists": False,
            "has_websites": False,
            "has_twitter": False,
            "websites": [],
            "socials": [],
            "error": str(e)
        }
    except Exception as e:
        return {
            "pair_found": False,
            "info_field_exists": False,
            "has_websites": False,
            "has_twitter": False,
            "websites": [],
            "socials": [],
            "error": f"Unexpected error: {str(e)}"
        }


def check_tokens(tokens: List[Dict], delay: float = 0.5):
    """
    Check all tokens with DexScreener API.
    
    Args:
        tokens: List of token dictionaries
        delay: Delay between API calls (seconds)
    """
    total = len(tokens)
    results = {
        'total_checked': 0,
        'pair_found': 0,
        'info_field_exists': 0,
        'has_websites': 0,
        'has_twitter': 0,
        'has_both_links': 0,
        'tokens_with_links': [],
        'errors': 0
    }
    
    print(f"\n{'='*80}")
    print(f"CHECKING {total} REJECTED TOKENS WITH DEXSCREENER API")
    print(f"{'='*80}\n")
    
    for i, token in enumerate(tokens, 1):
        mint = token['mint']
        mint_short = mint[:12] + "..."
        token_name = token.get('token_data', {}).get('name', 'N/A')
        created_at = token.get('created_at', 'N/A')
        
        timestamp = datetime.now().strftime('%H:%M:%S')
        print(f"[{timestamp}] [{i}/{total}] Checking: {mint_short} ({token_name})")
        
        # Check DexScreener
        status = check_dexscreener(mint)
        results['total_checked'] += 1
        
        if status['error']:
            print(f"  ❌ API Error: {status['error']}")
            results['errors'] += 1
        elif not status['pair_found']:
            print(f"  ⏳ Pair not found")
        elif not status['info_field_exists']:
            print(f"  ✅ Pair found | ❌ Info field: Not available")
            results['pair_found'] += 1
        else:
            results['pair_found'] += 1
            results['info_field_exists'] += 1
            
            has_website = status['has_websites']
            has_twitter = status['has_twitter']
            
            if has_website:
                results['has_websites'] += 1
            if has_twitter:
                results['has_twitter'] += 1
            if has_website and has_twitter:
                results['has_both_links'] += 1
                
                # Save token with links
                results['tokens_with_links'].append({
                    'mint': mint,
                    'name': token_name,
                    'created_at': created_at,
                    'websites': status['websites'],
                    'twitter': [s['url'] for s in status['socials'] if 'twitter' in s.get('type', '').lower() or 'twitter.com' in s.get('url', '').lower() or 'x.com' in s.get('url', '').lower()],
                    'all_socials': status['socials']
                })
            
            print(f"  ✅ Pair found | ✅ Info available")
            print(f"     Websites: {len(status['websites'])} | Socials: {len(status['socials'])}")
            if has_website:
                print(f"     ✅ Website: {status['websites'][0] if status['websites'] else 'N/A'}")
            if has_twitter:
                twitter_urls = [s['url'] for s in status['socials'] if 'twitter' in s.get('type', '').lower() or 'twitter.com' in s.get('url', '').lower() or 'x.com' in s.get('url', '').lower()]
                if twitter_urls:
                    print(f"     ✅ Twitter: {twitter_urls[0]}")
            
            if has_website and has_twitter:
                print(f"     🎉 HAS BOTH WEBSITE AND TWITTER!")
        
        # Delay to avoid rate limiting
        if i < total:
            time.sleep(delay)
        
        print()
    
    return results


def print_summary(results: Dict):
    """Print summary of results."""
    print(f"\n{'='*80}")
    print("SUMMARY")
    print(f"{'='*80}")
    print(f"Total Tokens Checked: {results['total_checked']}")
    print(f"Pairs Found: {results['pair_found']}")
    print(f"Info Field Exists: {results['info_field_exists']}")
    print(f"Has Websites: {results['has_websites']}")
    print(f"Has Twitter: {results['has_twitter']}")
    print(f"Has BOTH Website AND Twitter: {results['has_both_links']} 🎉")
    print(f"API Errors: {results['errors']}")
    print(f"{'='*80}\n")
    
    if results['has_both_links'] > 0:
        print(f"\n{'='*80}")
        print(f"TOKENS WITH BOTH WEBSITE AND TWITTER ({results['has_both_links']})")
        print(f"{'='*80}\n")
        
        for i, token in enumerate(results['tokens_with_links'], 1):
            print(f"Token #{i}:")
            print(f"  Mint: {token['mint']}")
            print(f"  Name: {token['name']}")
            print(f"  Created: {token['created_at']}")
            print(f"  Website: {token['websites'][0] if token['websites'] else 'N/A'}")
            print(f"  Twitter: {token['twitter'][0] if token['twitter'] else 'N/A'}")
            print()
    
    # Calculate percentages
    if results['total_checked'] > 0:
        print(f"\n{'='*80}")
        print("PERCENTAGES")
        print(f"{'='*80}")
        print(f"Pairs Found: {results['pair_found'] / results['total_checked'] * 100:.1f}%")
        print(f"Info Field Exists: {results['info_field_exists'] / results['total_checked'] * 100:.1f}%")
        print(f"Has Websites: {results['has_websites'] / results['total_checked'] * 100:.1f}%")
        print(f"Has Twitter: {results['has_twitter'] / results['total_checked'] * 100:.1f}%")
        print(f"Has BOTH Links: {results['has_both_links'] / results['total_checked'] * 100:.1f}%")
        print(f"{'='*80}\n")


def save_results(results: Dict, filename: Optional[str] = None):
    """Save results to JSON file."""
    if filename is None:
        filename = f"rejected_tokens_check_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    
    with open(filename, 'w') as f:
        json.dump(results, f, indent=2)
    
    print(f"💾 Results saved to: {filename}")


if __name__ == "__main__":
    import sys
    
    # Parse arguments
    limit = None
    delay = 0.5  # Default delay between API calls
    
    if len(sys.argv) > 1:
        try:
            limit = int(sys.argv[1])
        except ValueError:
            print(f"⚠️  Invalid limit argument: {sys.argv[1]}. Using all tokens.")
    
    if len(sys.argv) > 2:
        try:
            delay = float(sys.argv[2])
        except ValueError:
            print(f"⚠️  Invalid delay argument: {sys.argv[2]}. Using default 0.5s.")
    
    print("📖 Reading rejected tokens from database...")
    tokens = get_rejected_tokens(limit=limit)
    
    if not tokens:
        print("❌ No rejected tokens found in database")
        sys.exit(1)
    
    print(f"✅ Found {len(tokens)} rejected token(s)")
    
    if limit:
        print(f"   (Limited to first {limit} tokens)")
    
    print(f"⏱️  Delay between API calls: {delay}s")
    print(f"⏱️  Estimated time: ~{len(tokens) * delay / 60:.1f} minutes")
    
    # Check tokens
    results = check_tokens(tokens, delay=delay)
    
    # Print summary
    print_summary(results)
    
    # Save results
    save_results(results)
    
    print("✅ Done!")

