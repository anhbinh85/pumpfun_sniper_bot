#!/usr/bin/env python3
"""Check older rejected tokens (created 2+ hours ago) to see if DexScreener has indexed links."""

import sqlite3
import json
import time
import requests
from datetime import datetime, timedelta
from typing import List, Dict


def get_old_rejected_tokens(db_path: str = "sniper_bot.db", hours_ago: int = 2, limit: int = 50) -> List[Dict]:
    """Get rejected tokens created N hours ago or earlier."""
    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        # Calculate cutoff time
        cutoff = (datetime.now() - timedelta(hours=hours_ago)).strftime('%Y-%m-%d %H:%M:%S')
        
        query = """
            SELECT mint, bonding_curve, token_data_json, created_at, status
            FROM pending_tokens
            WHERE status = 'REJECTED'
            AND created_at <= ?
            ORDER BY created_at ASC
            LIMIT ?
        """
        
        cursor.execute(query, (cutoff, limit))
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


if __name__ == "__main__":
    import sys
    
    hours_ago = 2
    limit = 50
    delay = 0.5
    
    if len(sys.argv) > 1:
        try:
            hours_ago = int(sys.argv[1])
        except ValueError:
            pass
    
    if len(sys.argv) > 2:
        try:
            limit = int(sys.argv[2])
        except ValueError:
            pass
    
    if len(sys.argv) > 3:
        try:
            delay = float(sys.argv[3])
        except ValueError:
            pass
    
    print(f"📖 Reading rejected tokens from {hours_ago}+ hours ago...")
    tokens = get_old_rejected_tokens(hours_ago=hours_ago, limit=limit)
    
    if not tokens:
        print(f"❌ No rejected tokens found from {hours_ago}+ hours ago")
        sys.exit(0)
    
    print(f"✅ Found {len(tokens)} rejected token(s) from {hours_ago}+ hours ago")
    print(f"⏱️  Checking with DexScreener API (delay: {delay}s)...\n")
    
    results = {
        'total': len(tokens),
        'pair_found': 0,
        'info_field_exists': 0,
        'has_websites': 0,
        'has_twitter': 0,
        'has_both': 0,
        'tokens_with_both': []
    }
    
    for i, token in enumerate(tokens, 1):
        mint = token['mint']
        mint_short = mint[:12] + "..."
        name = token.get('token_data', {}).get('name', 'N/A')
        created_at = token.get('created_at', 'N/A')
        
        # Calculate age
        try:
            created = datetime.strptime(created_at, '%Y-%m-%d %H:%M:%S')
            age_hours = (datetime.now() - created).total_seconds() / 3600
        except:
            age_hours = 0
        
        timestamp = datetime.now().strftime('%H:%M:%S')
        print(f"[{timestamp}] [{i}/{len(tokens)}] {mint_short} ({name}) - {age_hours:.1f}h old")
        
        status = check_dexscreener(mint)
        
        if status['error']:
            print(f"  ❌ Error: {status['error']}")
        elif not status['pair_found']:
            print(f"  ⏳ Pair not found")
        elif not status['info_field_exists']:
            print(f"  ✅ Pair | ❌ Info field")
            results['pair_found'] += 1
        else:
            results['pair_found'] += 1
            results['info_field_exists'] += 1
            
            if status['has_websites']:
                results['has_websites'] += 1
            if status['has_twitter']:
                results['has_twitter'] += 1
            if status['has_websites'] and status['has_twitter']:
                results['has_both'] += 1
                results['tokens_with_both'].append({
                    'mint': mint,
                    'name': name,
                    'created_at': created_at,
                    'age_hours': age_hours,
                    'websites': status['websites'],
                    'twitter': [s['url'] for s in status['socials'] if 'twitter' in s.get('type', '').lower() or 'twitter.com' in s.get('url', '').lower() or 'x.com' in s.get('url', '').lower()]
                })
                print(f"  ✅ Pair | ✅ Info | 🎉 HAS BOTH WEBSITE & TWITTER!")
                if status['websites']:
                    print(f"     Website: {status['websites'][0]}")
                if status['has_twitter']:
                    twitter_urls = [s['url'] for s in status['socials'] if 'twitter' in s.get('type', '').lower() or 'twitter.com' in s.get('url', '').lower() or 'x.com' in s.get('url', '').lower()]
                    if twitter_urls:
                        print(f"     Twitter: {twitter_urls[0]}")
            else:
                print(f"  ✅ Pair | ✅ Info | Websites: {len(status['websites'])} | Twitter: {'Yes' if status['has_twitter'] else 'No'}")
        
        if i < len(tokens):
            time.sleep(delay)
        print()
    
    print(f"\n{'='*80}")
    print("SUMMARY")
    print(f"{'='*80}")
    print(f"Total Checked: {results['total']}")
    print(f"Pairs Found: {results['pair_found']} ({results['pair_found']/results['total']*100:.1f}%)")
    print(f"Info Field Exists: {results['info_field_exists']} ({results['info_field_exists']/results['total']*100:.1f}%)")
    print(f"Has Websites: {results['has_websites']} ({results['has_websites']/results['total']*100:.1f}%)")
    print(f"Has Twitter: {results['has_twitter']} ({results['has_twitter']/results['total']*100:.1f}%)")
    print(f"Has BOTH Links: {results['has_both']} ({results['has_both']/results['total']*100:.1f}%) 🎉")
    print(f"{'='*80}\n")
    
    if results['has_both'] > 0:
        print(f"\n{'='*80}")
        print(f"TOKENS WITH BOTH LINKS ({results['has_both']})")
        print(f"{'='*80}\n")
        for i, token in enumerate(results['tokens_with_both'], 1):
            print(f"{i}. {token['mint']}")
            print(f"   Name: {token['name']}")
            print(f"   Age: {token['age_hours']:.1f} hours")
            print(f"   Website: {token['websites'][0] if token['websites'] else 'N/A'}")
            print(f"   Twitter: {token['twitter'][0] if token['twitter'] else 'N/A'}")
            print()

