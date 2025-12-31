#!/usr/bin/env python3
"""Script to read and display contents of sniper_bot.db database."""

import sqlite3
import json
from datetime import datetime
from typing import List, Dict


def get_all_tokens(db_path: str = "sniper_bot.db") -> List[Dict]:
    """Get all tokens from the database."""
    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row  # Access columns by name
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


def get_statistics(db_path: str = "sniper_bot.db") -> Dict:
    """Get statistics about the database."""
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Count by status
        cursor.execute("""
            SELECT status, COUNT(*) as count
            FROM pending_tokens
            GROUP BY status
        """)
        status_counts = dict(cursor.fetchall())
        
        # Total count
        cursor.execute("SELECT COUNT(*) FROM pending_tokens")
        total_count = cursor.fetchone()[0]
        
        # Oldest and newest
        cursor.execute("""
            SELECT MIN(created_at), MAX(created_at)
            FROM pending_tokens
        """)
        oldest, newest = cursor.fetchone()
        
        conn.close()
        
        return {
            'total': total_count,
            'by_status': status_counts,
            'oldest': oldest,
            'newest': newest
        }
    except Exception as e:
        print(f"❌ Error getting statistics: {e}")
        return {}


def print_tokens(tokens: List[Dict], limit: int = None):
    """Print tokens in a readable format."""
    if not tokens:
        print("📭 No tokens found in database")
        return
    
    if limit:
        tokens = tokens[:limit]
        print(f"📊 Showing first {limit} tokens (out of {len(tokens)} total):\n")
    else:
        print(f"📊 All {len(tokens)} tokens in database:\n")
    
    for i, token in enumerate(tokens, 1):
        print(f"{'='*80}")
        print(f"Token #{i}")
        print(f"{'='*80}")
        print(f"Mint Address: {token['mint']}")
        print(f"Bonding Curve: {token['bonding_curve']}")
        print(f"Status: {token['status']}")
        print(f"Created At: {token['created_at']}")
        
        # Parse token data
        token_data = token.get('token_data', {})
        if token_data:
            print(f"\nToken Data:")
            print(f"  Name: {token_data.get('name', 'N/A')}")
            print(f"  Symbol: {token_data.get('symbol', 'N/A')}")
            print(f"  Dev Spend (SOL): {token_data.get('solAmount', 'N/A')}")
            print(f"  Market Cap (SOL): {token_data.get('marketCapSol', 'N/A')}")
        
        print()


def print_statistics(stats: Dict):
    """Print database statistics."""
    print(f"{'='*80}")
    print("DATABASE STATISTICS")
    print(f"{'='*80}")
    print(f"Total Tokens: {stats.get('total', 0)}")
    print(f"\nBy Status:")
    for status, count in stats.get('by_status', {}).items():
        print(f"  {status}: {count}")
    
    if stats.get('oldest'):
        print(f"\nOldest Token: {stats['oldest']}")
    if stats.get('newest'):
        print(f"Newest Token: {stats['newest']}")
    print(f"{'='*80}\n")


if __name__ == "__main__":
    import sys
    
    db_path = "sniper_bot.db"
    
    if len(sys.argv) > 1:
        db_path = sys.argv[1]
    
    print(f"📖 Reading database: {db_path}")
    print()
    
    # Get statistics
    stats = get_statistics(db_path)
    if stats:
        print_statistics(stats)
    
    # Get all tokens
    tokens = get_all_tokens(db_path)
    
    # Check if limit argument provided
    limit = None
    if len(sys.argv) > 2:
        try:
            limit = int(sys.argv[2])
        except ValueError:
            pass
    
    # Print tokens
    print_tokens(tokens, limit)
    
    # Export option
    if tokens and len(sys.argv) > 3 and sys.argv[3] == "--export":
        export_file = f"db_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(export_file, 'w') as f:
            json.dump(tokens, f, indent=2)
        print(f"💾 Exported to: {export_file}")

