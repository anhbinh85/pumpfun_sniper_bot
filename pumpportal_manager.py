"""PumpPortal WebSocket listener and transaction builder."""
import asyncio
import json
import websocket
import requests
from typing import Optional, Callable
from config import Config


class PumpPortalManager:
    """Manages WebSocket connection to PumpPortal and transaction building."""
    
    def __init__(self, on_token_created: Callable[[str, str, dict], None]):
        """
        Initialize PumpPortal manager.
        
        Args:
            on_token_created: Callback function(mint_address, bonding_curve_address, token_data)
        """
        self.on_token_created = on_token_created
        self.ws = None
        self.running = False
        self.should_stop = False  # Flag to stop reconnection attempts
        self.message_count = 0
        self.reconnect_delay = 1  # Start with 1 second delay
        self.max_reconnect_delay = 60  # Max 60 seconds between attempts
        self.last_error_was_dns = False  # Track if last error was DNS-related
        
    def _on_message(self, ws, message):
        """Handle incoming WebSocket messages."""
        from datetime import datetime
        import sys
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        self.message_count += 1
        
        # Force flush immediately
        sys.stdout.flush()
        
        try:
            # Debug: Log raw message (first 200 chars)
            message_preview = str(message)[:200] if len(str(message)) > 200 else str(message)
            print(f"[{timestamp}] 📨 WebSocket message received (length: {len(str(message))})", flush=True)
            print(f"[{timestamp}] 📄 Message preview: {message_preview}...", flush=True)
            
            data = json.loads(message)
            print(f"[{timestamp}] ✅ JSON parsed successfully", flush=True)
            print(f"[{timestamp}] 🔍 Message keys: {list(data.keys())}", flush=True)
            print(f"[{timestamp}] 🔍 txType: {data.get('txType')}", flush=True)
            
            # Check if this is a "create" event
            if data.get("txType") == "create":
                mint = data.get("mint")
                bonding_curve = data.get("bondingCurveKey")
                
                print(f"[{timestamp}] ✅ Found 'create' event!")
                print(f"[{timestamp}] 🔍 Mint: {mint}")
                print(f"[{timestamp}] 🔍 Bonding Curve: {bonding_curve}")
                
                if mint and bonding_curve:
                    print(f"\n[{timestamp}] 🆕 NEW PUMP.FUN TOKEN DETECTED")
                    print(f"[{timestamp}] 📍 Mint: {mint}")
                    print(f"[{timestamp}] 📍 Bonding Curve (from PumpPortal): {bonding_curve}")
                    print(f"[{timestamp}] 🔄 Starting filter process...")
                    # Call the callback with full token data (for zero-latency filtering)
                    self.on_token_created(mint, bonding_curve, data)
                else:
                    print(f"[{timestamp}] ⚠️  Missing mint or bonding_curve in create event")
            else:
                print(f"[{timestamp}] ℹ️  Non-create event (txType: {data.get('txType')}), ignoring...")
                
        except json.JSONDecodeError as e:
            print(f"[{timestamp}] ⚠️  JSON decode error: {e}")
            print(f"[{timestamp}] 📄 Raw message: {str(message)[:500]}")
        except Exception as e:
            print(f"[{timestamp}] ⚠️  Error processing message: {e}")
            import traceback
            traceback.print_exc()
    
    def _on_error(self, ws, error):
        """Handle WebSocket errors."""
        from datetime import datetime
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        error_str = str(error)
        print(f"[{timestamp}] ⚠️  WebSocket error: {error_str}", flush=True)
        
        # Check if it's a DNS resolution error and set flag
        if "name resolution" in error_str.lower() or "errno -3" in error_str.lower() or "temporary failure" in error_str.lower() or "-3" in error_str:
            self.last_error_was_dns = True
            print(f"[{timestamp}] 🌐 DNS resolution error detected - this is usually temporary", flush=True)
            print(f"[{timestamp}] 💡 Check your internet connection or DNS settings", flush=True)
        
        # Don't set running=False here - let _on_close handle it
    
    def _on_close(self, ws, close_status_code, close_msg):
        """Handle WebSocket close."""
        from datetime import datetime
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"[{timestamp}] 🔌 WebSocket connection closed", flush=True)
        if close_status_code:
            print(f"[{timestamp}]    Status code: {close_status_code}", flush=True)
        if close_msg:
            print(f"[{timestamp}]    Message: {close_msg}", flush=True)
        
        # Mark as not running, but don't stop if we should reconnect
        self.running = False
        
        # If we should stop (explicit stop), don't reconnect
        if self.should_stop:
            print(f"[{timestamp}] 🛑 Stopping WebSocket (explicit stop requested)", flush=True)
            return
        
        # Otherwise, trigger reconnection
        print(f"[{timestamp}] 🔄 Will attempt to reconnect...", flush=True)
    
    def _on_open(self, ws):
        """Handle WebSocket open."""
        from datetime import datetime
        import sys
        import threading
        import json
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"[{timestamp}] ✅ Connected to PumpPortal WebSocket")
        sys.stdout.flush()
        
        # Send subscription message for new token events
        try:
            subscription = {
                "method": "subscribeNewToken"
            }
            subscription_json = json.dumps(subscription)
            ws.send(subscription_json)
            print(f"[{timestamp}] 📤 Sent subscription: {subscription_json}")
            print(f"[{timestamp}] ⏳ Subscribed to new token creation events...")
            print(f"[{timestamp}] 💡 Waiting for token creation events...")
        except Exception as e:
            print(f"[{timestamp}] ❌ Failed to send subscription: {e}")
            import traceback
            traceback.print_exc()
        
        sys.stdout.flush()
        self.running = True
        self.message_count = 0
        # Reset reconnect delay on successful connection
        self.reconnect_delay = 1
        self.last_error_was_dns = False  # Reset DNS error flag on successful connection
        
        # Start a heartbeat monitor to show connection is alive
        def heartbeat():
            import time
            while self.running:
                time.sleep(60)  # Every minute
                if self.running:
                    ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                    print(f"[{ts}] 💓 Connection alive (messages received: {self.message_count})", flush=True)
        
        heartbeat_thread = threading.Thread(target=heartbeat, daemon=True)
        heartbeat_thread.start()
    
    def _connect_websocket(self):
        """Create and connect WebSocket (internal method for reconnection)."""
        import time
        from datetime import datetime
        
        url = "wss://pumpportal.fun/api/data"
        
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"[{timestamp}] 🔗 Connecting to {url}...", flush=True)
        
        try:
            self.ws = websocket.WebSocketApp(
                url,
                on_message=self._on_message,
                on_error=self._on_error,
                on_close=self._on_close,
                on_open=self._on_open
            )
            
            # Enable ping/pong to keep connection alive
            self.ws.run_forever(
                ping_interval=30,
                ping_timeout=10
            )
        except Exception as e:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            error_str = str(e)
            print(f"[{timestamp}] ⚠️  WebSocket run_forever error: {error_str}", flush=True)
            
            # Check for DNS errors
            if "name resolution" in error_str.lower() or "errno -3" in error_str.lower() or "temporary failure" in error_str.lower():
                self.last_error_was_dns = True
        finally:
            # Clean up
            if self.ws:
                try:
                    self.ws.close()
                except:
                    pass
            self.ws = None
            self.running = False
    
    def start_listener(self):
        """Start the WebSocket listener with automatic reconnection."""
        import time
        import threading
        from datetime import datetime
        
        self.should_stop = False
        
        def connection_loop():
            """Main connection loop with automatic reconnection."""
            while not self.should_stop:
                try:
                    # Reset DNS error flag before attempting connection
                    self.last_error_was_dns = False
                    
                    # Try to connect
                    self._connect_websocket()
                    
                    # If we get here, connection closed
                    # Only reconnect if we shouldn't stop
                    if not self.should_stop:
                        # For DNS errors, use shorter retry interval (5-15 seconds)
                        # For other errors, use exponential backoff (up to 60 seconds)
                        if self.last_error_was_dns:
                            # DNS errors: shorter, fixed intervals (5, 10, 15 seconds, then repeat 15s)
                            if self.reconnect_delay < 5:
                                self.reconnect_delay = 5
                            elif self.reconnect_delay < 15:
                                self.reconnect_delay = min(self.reconnect_delay + 5, 15)
                            # Keep at 15 seconds for persistent DNS errors
                        else:
                            # Normal exponential backoff
                            self.reconnect_delay = min(self.reconnect_delay * 2, self.max_reconnect_delay)
                        
                        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                        if self.last_error_was_dns:
                            print(f"[{timestamp}] ⏳ DNS error - waiting {self.reconnect_delay}s before retry (shorter interval)...", flush=True)
                        else:
                            print(f"[{timestamp}] ⏳ Waiting {self.reconnect_delay}s before reconnection attempt...", flush=True)
                        
                        # Wait before retry
                        time.sleep(self.reconnect_delay)
                        
                        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                        print(f"[{timestamp}] 🔄 Attempting to reconnect...", flush=True)
                    
                except KeyboardInterrupt:
                    # Allow keyboard interrupt to propagate
                    raise
                except Exception as e:
                    timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                    error_str = str(e)
                    print(f"[{timestamp}] ⚠️  Unexpected error in connection loop: {error_str}", flush=True)
                    import traceback
                    traceback.print_exc()
                    
                    # Check for DNS errors
                    if "name resolution" in error_str.lower() or "errno -3" in error_str.lower():
                        self.last_error_was_dns = True
                    
                    # Wait before retrying
                    if not self.should_stop:
                        if self.last_error_was_dns:
                            self.reconnect_delay = min(self.reconnect_delay + 5, 15)
                        else:
                            self.reconnect_delay = min(self.reconnect_delay * 2, self.max_reconnect_delay)
                        time.sleep(self.reconnect_delay)
        
        # Start connection loop in main thread (blocking)
        connection_loop()
    
    def stop(self):
        """Stop the WebSocket listener and prevent reconnection."""
        from datetime import datetime
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"[{timestamp}] 🛑 Stopping WebSocket listener...", flush=True)
        
        self.should_stop = True
        self.running = False
        
        if self.ws:
            try:
                self.ws.close()
            except:
                pass
            self.ws = None
    
    @staticmethod
    def get_buy_transaction(mint_address: str) -> Optional[bytes]:
        """
        Get buy transaction bytes from PumpPortal API.
        
        Args:
            mint_address: Token mint address to buy
            
        Returns:
            Transaction bytes if successful, None otherwise
        """
        try:
            # Derive Public Key from Config.PRIVATE_KEY
            import base58
            from solders.keypair import Keypair
            
            keypair = Keypair.from_bytes(base58.b58decode(Config.PRIVATE_KEY))
            wallet_pubkey_str = str(keypair.pubkey())
            
            url = "https://pumpportal.fun/api/trade-local"
            
            # Build payload with all required fields (STRICTLY STRINGS)
            # PumpPortal API expects string values, not floats
            payload = {
                "publicKey": wallet_pubkey_str,
                "action": "buy",
                "mint": mint_address,
                "denominatedInSol": "true",
                "amount": str(Config.TRADE_AMOUNT_SOL),      # Force string
                "slippage": str(Config.SLIPPAGE_PCT),        # Force string
                "priorityFee": f"{Config.JITO_TIP_SOL:.6f}", # Force string (formatted to prevent scientific notation)
                "pool": "pump"
            }
            
            response = requests.post(url, json=payload, timeout=5)
            response.raise_for_status()
            
            # Check Content-Type header to determine response format
            content_type = response.headers.get("Content-Type", "").lower()
            
            # If API returns raw binary (application/octet-stream), return it directly
            if "application/octet-stream" in content_type:
                from datetime import datetime
                timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                print(f"[{timestamp}] ✅ Received binary transaction (Content-Type: {content_type})")
                print(f"[{timestamp}] 📦 Transaction size: {len(response.content)} bytes")
                return response.content
            
            # Otherwise, try to parse as JSON
            try:
                data = response.json()
            except json.JSONDecodeError:
                from datetime import datetime
                timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                print(f"[{timestamp}] ⚠️  PumpPortal API Error. Status: {response.status_code}")
                print(f"[{timestamp}] ⚠️  Content-Type: {content_type}")
                print(f"[{timestamp}] ⚠️  Raw Response (first 200 chars): '{response.text[:200]}'")
                print(f"[{timestamp}] ⚠️  Response Headers: {dict(response.headers)}")
                return None
            
            # Check for errors in response
            if "errors" in data:
                from datetime import datetime
                timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                print(f"[{timestamp}] ❌ PumpPortal Logic Error: {data['errors']}")
                return None
            
            # Extract transaction bytes (base64 encoded)
            if "transaction" in data:
                import base64
                tx_bytes = base64.b64decode(data["transaction"])
                return tx_bytes
            else:
                from datetime import datetime
                timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                print(f"[{timestamp}] ⚠️  Unknown response format: {data}")
                return None
                
        except requests.exceptions.RequestException as e:
            from datetime import datetime
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ⚠️  Error fetching buy transaction: {e}")
            if hasattr(e, 'response') and e.response is not None:
                print(f"[{timestamp}] ⚠️  Response Status: {e.response.status_code}")
                print(f"[{timestamp}] ⚠️  Response Text: {e.response.text[:500]}")
            return None
        except Exception as e:
            from datetime import datetime
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ⚠️  Unexpected error building transaction: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    @staticmethod
    def get_sell_transaction(mint_address: str) -> Optional[bytes]:
        """
        Get sell transaction bytes from PumpPortal API (sells 100% of tokens).
        
        Args:
            mint_address: Token mint address to sell
            
        Returns:
            Transaction bytes if successful, None otherwise
        """
        try:
            # Derive Public Key from Config.PRIVATE_KEY
            import base58
            from solders.keypair import Keypair
            
            keypair = Keypair.from_bytes(base58.b58decode(Config.PRIVATE_KEY))
            wallet_pubkey_str = str(keypair.pubkey())
            
            url = "https://pumpportal.fun/api/trade-local"
            
            # Build payload for selling 100% of tokens
            # PumpPortal API: Use a very large percentage or "max" to sell all
            payload = {
                "publicKey": wallet_pubkey_str,
                "action": "sell",
                "mint": mint_address,
                "denominatedInSol": "false",  # Sell by token percentage
                "amount": "100",  # 100% of tokens
                "slippage": str(Config.SLIPPAGE_PCT),
                "priorityFee": f"{Config.JITO_TIP_SOL:.6f}",
                "pool": "pump"
            }
            
            response = requests.post(url, json=payload, timeout=5)
            response.raise_for_status()
            
            # Check Content-Type header
            content_type = response.headers.get("Content-Type", "").lower()
            
            if "application/octet-stream" in content_type:
                from datetime import datetime
                timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                print(f"[{timestamp}] ✅ Received binary sell transaction")
                print(f"[{timestamp}] 📦 Transaction size: {len(response.content)} bytes")
                return response.content
            
            # Try JSON
            try:
                data = response.json()
                from datetime import datetime
                timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                print(f"[{timestamp}] ⚠️  PumpPortal returned JSON instead of binary for sell")
                return None
            except json.JSONDecodeError:
                from datetime import datetime
                timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                print(f"[{timestamp}] ⚠️  PumpPortal API Error for sell. Status: {response.status_code}")
                return None
                
        except Exception as e:
            from datetime import datetime
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ⚠️  Error getting sell transaction: {e}")
            import traceback
            traceback.print_exc()
            return None

