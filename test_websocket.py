#!/usr/bin/env python3
"""Test script to verify PumpPortal WebSocket is receiving messages."""
import websocket
import json
import time
from datetime import datetime

class WebSocketTester:
    def __init__(self):
        self.message_count = 0
        self.create_events = 0
        
    def on_message(self, ws, message):
        self.message_count += 1
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        
        if self.message_count <= 5 or self.message_count % 10 == 0:
            print(f"[{timestamp}] 📨 Message #{self.message_count} received (len: {len(message)})")
        
        try:
            data = json.loads(message)
            
            # Log first few messages in detail
            if self.message_count <= 3:
                print(f"   Full data: {json.dumps(data, indent=2)[:300]}")
            
            # Check for create events
            if data.get('txType') == 'create':
                self.create_events += 1
                mint = data.get('mint', 'N/A')
                print(f"\n[{timestamp}] 🎯 CREATE EVENT #{self.create_events}!")
                print(f"   Mint: {mint}")
                print(f"   Full data keys: {list(data.keys())}")
                
        except json.JSONDecodeError:
            if self.message_count <= 3:
                print(f"   ⚠️  Not JSON: {str(message)[:200]}")
        except Exception as e:
            print(f"   ⚠️  Error: {e}")
    
    def on_error(self, ws, error):
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"[{timestamp}] ❌ WebSocket error: {error}")
    
    def on_close(self, ws, close_status_code, close_msg):
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"\n[{timestamp}] 🔌 WebSocket closed")
        print(f"   Status: {close_status_code}")
        print(f"   Message: {close_msg}")
        print(f"   Total messages received: {self.message_count}")
        print(f"   Create events: {self.create_events}")
    
    def on_open(self, ws):
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"[{timestamp}] ✅ WebSocket connected successfully!")
        print(f"[{timestamp}] ⏳ Listening for messages...")

if __name__ == "__main__":
    print("="*60)
    print("🔍 PumpPortal WebSocket Test")
    print("="*60)
    print("Testing connection to: wss://pumpportal.fun/api/data")
    print("="*60)
    print()
    
    tester = WebSocketTester()
    
    ws = websocket.WebSocketApp(
        "wss://pumpportal.fun/api/data",
        on_message=tester.on_message,
        on_error=tester.on_error,
        on_close=tester.on_close,
        on_open=tester.on_open
    )
    
    try:
        # Run for 60 seconds
        print("⏱️  Running for 60 seconds...")
        ws.run_forever()
    except KeyboardInterrupt:
        print("\n🛑 Interrupted by user")
        ws.close()
        print(f"📊 Final stats:")
        print(f"   Total messages: {tester.message_count}")
        print(f"   Create events: {tester.create_events}")

