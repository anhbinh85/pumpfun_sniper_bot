#!/usr/bin/env python3
"""
Test script to measure DexScreener indexing time for newly created tokens.

Logic:
1. Connect to PumpPortal WebSocket to detect new token creations in real-time
2. When a new token is detected, start monitoring DexScreener API at intervals
3. Track when:
   - Token pair appears in DexScreener
   - Info field (social links) appears
   - Website and Twitter links are available
4. Record timestamps and results to understand actual indexing behavior
"""

import time
import json
import websocket
import threading
from datetime import datetime
from typing import Dict, Optional
import requests


class DexScreenerIndexingTester:
    """Test tool to measure DexScreener indexing times for new tokens."""
    
    def __init__(self):
        self.running = False
        self.ws = None
        self.test_results = []
        self.monitoring_tokens = {}  # Track tokens being monitored
    
    def check_dexscreener(self, mint_address: str) -> Dict:
        """
        Check DexScreener API for a token and return status.
        
        Returns:
            Dict with:
            - pair_found: bool
            - info_field_exists: bool
            - has_websites: bool
            - has_twitter: bool
            - websites_count: int
            - socials_count: int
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
                    "websites_count": 0,
                    "socials_count": 0,
                    "error": None
                }
            
            first_pair = pairs[0]
            
            # Check if info field exists
            info = first_pair.get("info")
            info_field_exists = info is not None and isinstance(info, dict)
            
            websites_count = 0
            socials_count = 0
            has_websites = False
            has_twitter = False
            
            if info_field_exists:
                websites = info.get("websites", [])
                socials = info.get("socials", [])
                
                websites_count = len(websites) if isinstance(websites, list) else 0
                socials_count = len(socials) if isinstance(socials, list) else 0
                has_websites = websites_count > 0
                
                # Check for Twitter
                if isinstance(socials, list):
                    for social in socials:
                        if isinstance(social, dict):
                            social_type = social.get("type", "").lower()
                            social_url = social.get("url", "").lower()
                            if social_type == "twitter" or "twitter.com" in social_url or "x.com" in social_url:
                                has_twitter = True
                                break
                        elif isinstance(social, str):
                            if "twitter.com" in social.lower() or "x.com" in social.lower():
                                has_twitter = True
                                break
            
            return {
                "pair_found": True,
                "info_field_exists": info_field_exists,
                "has_websites": has_websites,
                "has_twitter": has_twitter,
                "websites_count": websites_count,
                "socials_count": socials_count,
                "error": None
            }
            
        except requests.exceptions.RequestException as e:
            return {
                "pair_found": False,
                "info_field_exists": False,
                "has_websites": False,
                "has_twitter": False,
                "websites_count": 0,
                "socials_count": 0,
                "error": str(e)
            }
    
    def monitor_token(self, mint_address: str, created_at: datetime):
        """
        Monitor a token's DexScreener indexing status at intervals.
        
        Checks every 10 seconds for up to 5 minutes (30 checks total).
        """
        token_short = mint_address[:12]
        print(f"\n{'='*80}")
        print(f"[{datetime.now().strftime('%H:%M:%S')}] 🎯 STARTING MONITORING: {token_short}...")
        print(f"{'='*80}")
        
        check_intervals = [
            5, 10, 15, 20, 30,  # First minute: frequent checks
            45, 60,             # 1 minute mark
            90, 120,            # 2 minute mark
            150, 180,           # 3 minute mark
            240, 300            # 4-5 minute marks
        ]
        
        results = {
            "mint": mint_address,
            "created_at": created_at.isoformat(),
            "checks": []
        }
        
        start_time = time.time()
        
        for check_seconds in check_intervals:
            # Wait until it's time for this check
            elapsed = time.time() - start_time
            wait_time = check_seconds - elapsed
            if wait_time > 0:
                time.sleep(wait_time)
            
            elapsed_actual = time.time() - start_time
            timestamp = datetime.now()
            
            print(f"\n[{timestamp.strftime('%H:%M:%S')}] ⏱️  Check at +{elapsed_actual:.1f}s (target: {check_seconds}s)")
            
            status = self.check_dexscreener(mint_address)
            
            check_result = {
                "check_seconds": check_seconds,
                "actual_seconds": elapsed_actual,
                "timestamp": timestamp.isoformat(),
                "pair_found": status["pair_found"],
                "info_field_exists": status["info_field_exists"],
                "has_websites": status["has_websites"],
                "has_twitter": status["has_twitter"],
                "websites_count": status["websites_count"],
                "socials_count": status["socials_count"],
                "error": status.get("error")
            }
            results["checks"].append(check_result)
            
            # Print status
            if status["error"]:
                print(f"  ❌ API Error: {status['error']}")
            elif not status["pair_found"]:
                print(f"  ⏳ Pair: Not found yet")
            elif not status["info_field_exists"]:
                print(f"  ✅ Pair: Found | ❌ Info field: Not available yet")
            else:
                print(f"  ✅ Pair: Found | ✅ Info: Available")
                print(f"     Websites: {status['websites_count']} | Socials: {status['socials_count']}")
                if status["has_websites"]:
                    print(f"     ✅ Website: Found")
                if status["has_twitter"]:
                    print(f"     ✅ Twitter: Found")
                
                # If we have both website and Twitter, we found what we need
                if status["has_websites"] and status["has_twitter"]:
                    print(f"  🎉 COMPLETE: Both website and Twitter found at +{elapsed_actual:.1f}s")
        
        # Find key milestones
        milestones = {
            "pair_first_seen": None,
            "info_first_seen": None,
            "website_first_seen": None,
            "twitter_first_seen": None,
            "both_links_first_seen": None
        }
        
        for check in results["checks"]:
            if milestones["pair_first_seen"] is None and check["pair_found"]:
                milestones["pair_first_seen"] = check["actual_seconds"]
            
            if milestones["info_first_seen"] is None and check["info_field_exists"]:
                milestones["info_first_seen"] = check["actual_seconds"]
            
            if milestones["website_first_seen"] is None and check["has_websites"]:
                milestones["website_first_seen"] = check["actual_seconds"]
            
            if milestones["twitter_first_seen"] is None and check["has_twitter"]:
                milestones["twitter_first_seen"] = check["actual_seconds"]
            
            if milestones["both_links_first_seen"] is None and check["has_websites"] and check["has_twitter"]:
                milestones["both_links_first_seen"] = check["actual_seconds"]
        
        results["milestones"] = milestones
        
        # Print summary
        print(f"\n{'='*80}")
        print(f"[{datetime.now().strftime('%H:%M:%S')}] 📊 MONITORING COMPLETE: {token_short}")
        print(f"{'='*80}")
        print("Key Milestones:")
        if milestones["pair_first_seen"]:
            print(f"  ✅ Pair first seen: {milestones['pair_first_seen']:.1f}s")
        else:
            print(f"  ❌ Pair never appeared")
        
        if milestones["info_first_seen"]:
            print(f"  ✅ Info field first seen: {milestones['info_first_seen']:.1f}s")
        else:
            print(f"  ❌ Info field never appeared")
        
        if milestones["website_first_seen"]:
            print(f"  ✅ Website first seen: {milestones['website_first_seen']:.1f}s")
        else:
            print(f"  ❌ Website never appeared")
        
        if milestones["twitter_first_seen"]:
            print(f"  ✅ Twitter first seen: {milestones['twitter_first_seen']:.1f}s")
        else:
            print(f"  ❌ Twitter never appeared")
        
        if milestones["both_links_first_seen"]:
            print(f"  🎉 Both links first seen: {milestones['both_links_first_seen']:.1f}s")
            print(f"  💡 RECOMMENDED WAIT_TIME_SECONDS: {int(milestones['both_links_first_seen']) + 10}s")
        else:
            print(f"  ❌ Both links never appeared (within 5 minutes)")
        
        print(f"{'='*80}\n")
        
        self.test_results.append(results)
        
        # Save results to file
        self.save_results()
    
    def save_results(self):
        """Save test results to JSON file."""
        filename = f"dexscreener_indexing_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(filename, 'w') as f:
            json.dump(self.test_results, f, indent=2)
        print(f"💾 Results saved to: {filename}")
    
    def _on_message(self, ws, message):
        """Handle WebSocket messages from PumpPortal."""
        try:
            data = json.loads(message)
            
            # Debug: Log message type (but only occasionally to avoid spam)
            tx_type = data.get("txType", "unknown")
            if hasattr(self, '_msg_count'):
                self._msg_count += 1
            else:
                self._msg_count = 1
            
            # Log every 10th message to show we're receiving data
            if self._msg_count % 10 == 0:
                timestamp = datetime.now().strftime('%H:%M:%S')
                print(f"[{timestamp}] 📊 Messages received: {self._msg_count} (last type: {tx_type})", flush=True)
            
            # Only process 'create' events
            if tx_type != "create":
                return
            
            mint_address = data.get("mint")
            if not mint_address:
                return
            
            # Don't monitor if already monitoring this token
            if mint_address in self.monitoring_tokens:
                return
            
            timestamp = datetime.now()
            print(f"\n[{timestamp.strftime('%H:%M:%S')}] 🆕 NEW TOKEN DETECTED: {mint_address[:12]}...", flush=True)
            
            # Start monitoring in a separate thread
            self.monitoring_tokens[mint_address] = timestamp
            thread = threading.Thread(
                target=self.monitor_token,
                args=(mint_address, timestamp),
                daemon=True
            )
            thread.start()
            
        except json.JSONDecodeError as e:
            # Log JSON decode errors occasionally
            if not hasattr(self, '_json_error_count'):
                self._json_error_count = 0
            self._json_error_count += 1
            if self._json_error_count <= 3:  # Log first 3 errors
                timestamp = datetime.now().strftime('%H:%M:%S')
                print(f"[{timestamp}] ⚠️  JSON decode error: {e}", flush=True)
        except Exception as e:
            timestamp = datetime.now().strftime('%H:%M:%S')
            print(f"[{timestamp}] ❌ Error processing message: {e}", flush=True)
            import traceback
            traceback.print_exc()
    
    def _on_error(self, ws, error):
        """Handle WebSocket errors."""
        print(f"❌ WebSocket error: {error}")
    
    def _on_close(self, ws, close_status_code, close_msg):
        """Handle WebSocket close."""
        print(f"🔌 WebSocket closed")
        self.running = False
    
    def _on_open(self, ws):
        """Handle WebSocket open."""
        print(f"✅ Connected to PumpPortal WebSocket", flush=True)
        # Send subscription message
        subscription = json.dumps({"method": "subscribeNewToken"})
        ws.send(subscription)
        print(f"📤 Sent subscription: {subscription}", flush=True)
        print(f"🎯 Monitoring for new tokens...", flush=True)
        print(f"📊 Will check DexScreener at: 5s, 10s, 15s, 20s, 30s, 45s, 60s, 90s, 120s, 150s, 180s, 240s, 300s", flush=True)
        print(f"⏱️  Monitoring duration: 5 minutes per token", flush=True)
        print(f"💾 Results will be saved to JSON file\n", flush=True)
        self.running = True
    
    def start(self):
        """Start the test monitoring."""
        url = "wss://pumpportal.fun/api/data"
        print(f"🔗 Connecting to {url}...")
        
        self.ws = websocket.WebSocketApp(
            url,
            on_message=self._on_message,
            on_error=self._on_error,
            on_close=self._on_close,
            on_open=self._on_open
        )
        
        self.ws.run_forever(ping_interval=30, ping_timeout=10)
    
    def stop(self):
        """Stop the test monitoring."""
        self.running = False
        if self.ws:
            self.ws.close()


if __name__ == "__main__":
    print("="*80)
    print("DEXSCREENER INDEXING TIME TESTER")
    print("="*80)
    print("This script will:")
    print("1. Connect to PumpPortal WebSocket to detect new tokens")
    print("2. Monitor each new token's DexScreener indexing status")
    print("3. Track when pairs, info fields, and social links appear")
    print("4. Save results to JSON file for analysis")
    print("="*80)
    print()
    
    tester = DexScreenerIndexingTester()
    
    try:
        tester.start()
    except KeyboardInterrupt:
        print("\n\n🛑 Stopping tester...")
        tester.stop()
        print("✅ Test completed. Check JSON file for results.")

