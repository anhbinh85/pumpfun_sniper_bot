#!/usr/bin/env python3
"""Check ALL tokens in database with DexScreener API and record tokens with links."""

import sqlite3
import json
import time
import requests
from datetime import datetime
from typing import List, Dict, Optional


def get_all_tokens(db_path: str = "sniper_bot.db") -> List[Dict]:
    """Get all tokens from the database."""
    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT mint, bonding_curve, token_data_json, created_at, status
            FROM pending_tokens
            ORDER BY created_at DESC
        """)
        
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
    """Check DexScreener API for a token."""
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
                        
                        if social_type == "twitter" or "twitter.com" in social_url.lower() or "x.com" in social_url.lower():
                            has_twitter = True
                    elif isinstance(item, str):
                        socials.append({"type": "unknown", "url": item})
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
        
    except Exception as e:
        return {
            "pair_found": False,
            "info_field_exists": False,
            "has_websites": False,
            "has_twitter": False,
            "websites": [],
            "socials": [],
            "error": str(e)
        }


def check_all_tokens(tokens: List[Dict], delay: float = 0.5):
    """Check all tokens and collect results."""
    total = len(tokens)
    results = {
        'total_checked': 0,
        'pair_found': 0,
        'info_field_exists': 0,
        'has_websites': 0,
        'has_twitter': 0,
        'has_both_links': 0,
        'tokens_with_links': [],
        'tokens_with_website_only': [],
        'tokens_with_twitter_only': [],
        'errors': 0,
        'check_timestamp': datetime.now().isoformat()
    }
    
    print(f"\n{'='*80}")
    print(f"CHECKING ALL {total} TOKENS IN DATABASE")
    print(f"{'='*80}\n")
    
    for i, token in enumerate(tokens, 1):
        mint = token['mint']
        mint_short = mint[:12] + "..."
        token_name = token.get('token_data', {}).get('name', 'N/A')
        created_at = token.get('created_at', 'N/A')
        status = token.get('status', 'UNKNOWN')
        
        timestamp = datetime.now().strftime('%H:%M:%S')
        print(f"[{timestamp}] [{i}/{total}] {mint_short} | {status} | {token_name}")
        
        # Check DexScreener
        dex_status = check_dexscreener(mint)
        results['total_checked'] += 1
        
        if dex_status['error']:
            print(f"  ❌ API Error: {dex_status['error']}")
            results['errors'] += 1
        elif not dex_status['pair_found']:
            print(f"  ⏳ Pair not found")
        elif not dex_status['info_field_exists']:
            print(f"  ✅ Pair | ❌ Info field")
            results['pair_found'] += 1
        else:
            results['pair_found'] += 1
            results['info_field_exists'] += 1
            
            has_website = dex_status['has_websites']
            has_twitter = dex_status['has_twitter']
            
            if has_website:
                results['has_websites'] += 1
            if has_twitter:
                results['has_twitter'] += 1
            if has_website and has_twitter:
                results['has_both_links'] += 1
            
            # Record token with links
            token_record = {
                'mint': mint,
                'name': token_name,
                'symbol': token.get('token_data', {}).get('symbol', 'N/A'),
                'created_at': created_at,
                'status': status,
                'websites': dex_status['websites'],
                'twitter': [s['url'] for s in dex_status['socials'] if 'twitter' in s.get('type', '').lower() or 'twitter.com' in s.get('url', '').lower() or 'x.com' in s.get('url', '').lower()],
                'all_socials': dex_status['socials'],
                'has_website': has_website,
                'has_twitter': has_twitter,
                'has_both': has_website and has_twitter
            }
            
            if has_website and has_twitter:
                results['tokens_with_links'].append(token_record)
                print(f"  ✅ Pair | ✅ Info | 🎉 HAS BOTH WEBSITE & TWITTER!")
                print(f"     Website: {dex_status['websites'][0] if dex_status['websites'] else 'N/A'}")
                twitter_urls = [s['url'] for s in dex_status['socials'] if 'twitter' in s.get('type', '').lower() or 'twitter.com' in s.get('url', '').lower() or 'x.com' in s.get('url', '').lower()]
                if twitter_urls:
                    print(f"     Twitter: {twitter_urls[0]}")
            elif has_website:
                results['tokens_with_website_only'].append(token_record)
                print(f"  ✅ Pair | ✅ Info | ✅ Website only: {dex_status['websites'][0] if dex_status['websites'] else 'N/A'}")
            elif has_twitter:
                results['tokens_with_twitter_only'].append(token_record)
                twitter_urls = [s['url'] for s in dex_status['socials'] if 'twitter' in s.get('type', '').lower() or 'twitter.com' in s.get('url', '').lower() or 'x.com' in s.get('url', '').lower()]
                print(f"  ✅ Pair | ✅ Info | ✅ Twitter only: {twitter_urls[0] if twitter_urls else 'N/A'}")
            else:
                print(f"  ✅ Pair | ✅ Info | No links")
        
        # Delay to avoid rate limiting
        if i < total:
            time.sleep(delay)
    
    return results


def print_summary(results: Dict):
    """Print summary of results."""
    print(f"\n{'='*80}")
    print("SUMMARY")
    print(f"{'='*80}")
    print(f"Total Tokens Checked: {results['total_checked']}")
    print(f"Pairs Found: {results['pair_found']} ({results['pair_found']/results['total_checked']*100:.1f}%)")
    print(f"Info Field Exists: {results['info_field_exists']} ({results['info_field_exists']/results['total_checked']*100:.1f}%)")
    print(f"Has Websites: {results['has_websites']} ({results['has_websites']/results['total_checked']*100:.1f}%)")
    print(f"Has Twitter: {results['has_twitter']} ({results['has_twitter']/results['total_checked']*100:.1f}%)")
    print(f"Has BOTH Website AND Twitter: {results['has_both_links']} ({results['has_both_links']/results['total_checked']*100:.1f}%) 🎉")
    print(f"API Errors: {results['errors']}")
    print(f"{'='*80}\n")
    
    # Print tokens with both links
    if results['has_both_links'] > 0:
        print(f"\n{'='*80}")
        print(f"TOKENS WITH BOTH WEBSITE AND TWITTER ({results['has_both_links']})")
        print(f"{'='*80}\n")
        
        for i, token in enumerate(results['tokens_with_links'], 1):
            print(f"{i}. {token['mint']}")
            print(f"   Name: {token['name']} ({token['symbol']})")
            print(f"   Created At: {token['created_at']}")
            print(f"   Status: {token['status']}")
            print(f"   Website: {token['websites'][0] if token['websites'] else 'N/A'}")
            print(f"   Twitter: {token['twitter'][0] if token['twitter'] else 'N/A'}")
            print()
    
    # Print tokens with website only
    if results['tokens_with_website_only']:
        print(f"\n{'='*80}")
        print(f"TOKENS WITH WEBSITE ONLY ({len(results['tokens_with_website_only'])})")
        print(f"{'='*80}\n")
        
        for i, token in enumerate(results['tokens_with_website_only'], 1):
            print(f"{i}. {token['mint']}")
            print(f"   Name: {token['name']} ({token['symbol']})")
            print(f"   Created At: {token['created_at']}")
            print(f"   Status: {token['status']}")
            print(f"   Website: {token['websites'][0] if token['websites'] else 'N/A'}")
            print()
    
    # Print tokens with Twitter only
    if results['tokens_with_twitter_only']:
        print(f"\n{'='*80}")
        print(f"TOKENS WITH TWITTER ONLY ({len(results['tokens_with_twitter_only'])})")
        print(f"{'='*80}\n")
        
        for i, token in enumerate(results['tokens_with_twitter_only'], 1):
            print(f"{i}. {token['mint']}")
            print(f"   Name: {token['name']} ({token['symbol']})")
            print(f"   Created At: {token['created_at']}")
            print(f"   Status: {token['status']}")
            print(f"   Twitter: {token['twitter'][0] if token['twitter'] else 'N/A'}")
            print()


def save_results(results: Dict, filename: Optional[str] = None):
    """Save results to JSON file."""
    if filename is None:
        filename = f"all_tokens_links_check_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    
    with open(filename, 'w') as f:
        json.dump(results, f, indent=2)
    
    print(f"💾 Results saved to: {filename}")


if __name__ == "__main__":
    import sys
    
    delay = 0.5  # Default delay between API calls
    
    if len(sys.argv) > 1:
        try:
            delay = float(sys.argv[1])
        except ValueError:
            print(f"⚠️  Invalid delay argument: {sys.argv[1]}. Using default 0.5s.")
    
    print("📖 Reading all tokens from database...")
    tokens = get_all_tokens()
    
    if not tokens:
        print("❌ No tokens found in database")
        sys.exit(1)
    
    print(f"✅ Found {len(tokens)} token(s) in database")
    print(f"⏱️  Delay between API calls: {delay}s")
    print(f"⏱️  Estimated time: ~{len(tokens) * delay / 60:.1f} minutes")
    
    # Check all tokens
    results = check_all_tokens(tokens, delay=delay)
    
    # Print summary
    print_summary(results)
    
    # Save results
    save_results(results)
    
    print("✅ Done!")

