"""Jito bundle manager for executing transactions."""
import base64
import requests
from solders.transaction import VersionedTransaction
from solders.system_program import transfer, TransferParams
from solders.keypair import Keypair
from solders.pubkey import Pubkey
from solders.compute_budget import set_compute_unit_limit, set_compute_unit_price
from solana.rpc.api import Client
from config import Config
import base58
from pumpportal_manager import PumpPortalManager


class JitoManager:
    """Manages Jito bundle creation and submission."""
    
    def __init__(self):
        """Initialize Jito manager with wallet from config."""
        try:
            # 1. Setup Wallet
            private_key_bytes = base58.b58decode(Config.PRIVATE_KEY)
            self.keypair = Keypair.from_bytes(private_key_bytes)
            self.wallet_pubkey = self.keypair.pubkey()
            
            # 2. Setup RPC Client (Needed for Blockhash)
            self.client = Client(Config.RPC_URL)
            
            print(f"✅ Wallet loaded: {self.wallet_pubkey}")
        except Exception as e:
            raise ValueError(f"Failed to load private key: {e}")
    
    def create_tip_transaction(self) -> VersionedTransaction:
        """
        Create a signed tip transaction to Jito tip account.
        """
        try:
            from solders.message import MessageV0
            
            # 1. Get Jito Tip Account
            tip_account = Pubkey.from_string(Config.JITO_TIP_ACCOUNT)
            
            # 2. Create Transfer Instruction
            # Convert SOL to Lamports (1 SOL = 1e9 Lamports)
            tip_lamports = int(Config.JITO_TIP_SOL * 1_000_000_000)
            
            transfer_ix = transfer(
                TransferParams(
                    from_pubkey=self.wallet_pubkey,
                    to_pubkey=tip_account,
                    lamports=tip_lamports
                )
            )
            
            # 3. Get Recent Blockhash (CRITICAL)
            # We need a fresh blockhash for the transaction to be valid
            latest_blockhash = self.client.get_latest_blockhash().value.blockhash
            
            # 4. Compile Message
            message = MessageV0.try_compile(
                payer=self.wallet_pubkey,
                instructions=[transfer_ix],
                address_lookup_table_accounts=[],
                recent_blockhash=latest_blockhash
            )
            
            # 5. Sign Transaction
            return VersionedTransaction(message, [self.keypair])
            
        except Exception as e:
            print(f"⚠️  Error creating tip transaction: {e}")
            raise e
    
    def sign_and_bundle(self, transaction_bytes: bytes) -> tuple[bool, str | None]:
        """
        Sign the transaction and send it as a bundle (Jito/NextBlock).
        
        CRITICAL: Both transactions must be serialized to Base64 STRINGS (not bytes)
        before being added to the bundle list.
        """
        try:
            from solders.transaction import VersionedTransaction
            
            # 1. Deserialize the PumpPortal Transaction
            buy_tx = VersionedTransaction.from_bytes(transaction_bytes)
            
            # Debug: Check original transaction structure
            from datetime import datetime
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            original_signatures = buy_tx.signatures
            print(f"[{timestamp}] 🔍 Original transaction has {len(original_signatures)} signature(s)")
            
            # Check if the signature is a default/zero signature (unsigned)
            from solders.signature import Signature
            default_sig = Signature.default()
            is_unsigned = original_signatures[0] == default_sig if original_signatures else False
            
            if is_unsigned:
                print(f"[{timestamp}] 🔍 Transaction is UNSIGNED - will sign with our keypair")
                # Sign the transaction using constructor method (simplest and most reliable)
                # This preserves the exact message structure from PumpPortal
                message = buy_tx.message
                signed_buy_tx = VersionedTransaction(message, [self.keypair])
                print(f"[{timestamp}] ✅ Signed using constructor method")
            else:
                print(f"[{timestamp}] 🔍 Transaction is ALREADY SIGNED - using as-is")
                # Transaction is already signed (by PumpPortal on our behalf)
                # Use it directly without modification
                signed_buy_tx = buy_tx
            
            # Verify the transaction structure
            new_signatures = signed_buy_tx.signatures
            print(f"[{timestamp}] 🔍 Final transaction has {len(new_signatures)} signature(s)")
            
            # 3. Verify the transaction can be serialized AND decoded (critical validation)
            try:
                buy_tx_bytes = bytes(signed_buy_tx)
                if len(buy_tx_bytes) == 0:
                    print(f"[{timestamp}] ❌ Error: Transaction serialization produced empty bytes")
                    return False, None
                
                # CRITICAL: Verify the transaction can be decoded back (round-trip test)
                # This ensures Jito will be able to decode it
                try:
                    test_decode = VersionedTransaction.from_bytes(buy_tx_bytes)
                    print(f"[{timestamp}] ✅ Transaction round-trip validation passed (can be decoded)")
                    
                        
                except Exception as decode_error:
                    print(f"[{timestamp}] ❌ CRITICAL: Transaction cannot be decoded after signing!")
                    print(f"[{timestamp}] Decode error: {decode_error}")
                    import traceback
                    traceback.print_exc()
                    return False, None
                    
            except Exception as e:
                print(f"[{timestamp}] ❌ Error: Failed to serialize transaction: {e}")
                import traceback
                traceback.print_exc()
                return False, None
            
            # 4. Create the Tip Transaction (Bribe)
            tip_tx = self.create_tip_transaction()
            tip_tx_bytes = bytes(tip_tx)
            
            # 5. CRITICAL: Serialize BOTH transactions to Base64 STRINGS
            # Encode to Base64 and decode to UTF-8 string (required by Jito API)
            b64_buy_tx = base64.b64encode(buy_tx_bytes).decode("utf-8")
            b64_tip_tx = base64.b64encode(tip_tx_bytes).decode("utf-8")
            
            # Validate Base64 strings are not empty
            if not b64_buy_tx or not b64_tip_tx:
                print("❌ Error: Base64 encoding produced empty strings")
                return False, None
            
            # Debug: Log transaction sizes and verify Base64
            from datetime import datetime
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] 📦 Buy TX: {len(buy_tx_bytes)} bytes -> Base64: {len(b64_buy_tx)} chars")
            print(f"[{timestamp}] 📦 Tip TX: {len(tip_tx_bytes)} bytes -> Base64: {len(b64_tip_tx)} chars")
            
            # Verify Base64 can be decoded back (sanity check)
            try:
                decoded_buy = base64.b64decode(b64_buy_tx)
                if decoded_buy != buy_tx_bytes:
                    print(f"[{timestamp}] ⚠️  WARNING: Base64 decode mismatch for buy transaction!")
                else:
                    print(f"[{timestamp}] ✅ Base64 encoding verified (buy transaction)")
            except Exception as e:
                print(f"[{timestamp}] ⚠️  Base64 decode test failed: {e}")
            
            # 6. Build Bundle (Buy First, Tip Second)
            # Bundle must contain Base64 STRINGS, not bytes
            bundle = [b64_buy_tx, b64_tip_tx]
            
            # Debug: Log first few chars of Base64 to verify format
            print(f"[{timestamp}] 🔍 Buy TX Base64 preview: {b64_buy_tx[:50]}...")
            print(f"[{timestamp}] 🔍 Tip TX Base64 preview: {b64_tip_tx[:50]}...")
            
            # 7. Send bundle
            return self.send_bundle(bundle)
            
        except Exception as e:
            print(f"⚠️  Error signing/bundling: {e}")
            import traceback
            traceback.print_exc()
            return False, None
    
    def send_bundle(self, bundle: list[str]) -> tuple[bool, str | None]:
        """
        Send bundle to Jito Block Engine with UUID and Smart Retries.
        
        Generates a new UUID for EVERY retry attempt to bypass cache/spam filters.
        Implements exponential backoff for 429 rate limit errors.
        """
        import uuid
        import time
        
        url = Config.JITO_BLOCK_ENGINE_URL
        max_retries = 3
        
        for attempt in range(max_retries):
            try:
                # 1. Generate NEW Unique Request ID on EVERY attempt
                # This bypasses rate limiters that check for duplicate request IDs
                request_id = str(uuid.uuid4())
                
                # CRITICAL FIX: According to Jito docs, params must be:
                # [array_of_transactions, {encoding: "base64"}]
                payload = {
                    "jsonrpc": "2.0",
                    "id": request_id,  # Fresh UUID for each retry
                    "method": "sendBundle",
                    "params": [
                        bundle,  # Array of base64-encoded transaction strings
                        {
                            "encoding": "base64"  # REQUIRED: Specify base64 encoding
                        }
                    ]
                }
                
                # 2. Send with short timeout
                response = requests.post(url, json=payload, timeout=2)
                
                # 3. Handle Response
                if response.status_code == 200:
                    result = response.json()
                    if "result" in result:
                        bundle_id = result.get("result")
                        print(f"✅ Bundle sent successfully! Bundle ID: {bundle_id}")
                        return True, bundle_id
                    else:
                        error = result.get("error", {})
                        error_msg = error.get("message", str(error)) if isinstance(error, dict) else str(error)
                        print(f"❌ Jito Rejected (Attempt {attempt+1}/{max_retries}): {error_msg}")
                        # Don't retry on rejection - it's a permanent failure
                        return False, None
                        
                elif response.status_code == 429:
                    # Rate limited - retry with backoff
                    if attempt < max_retries - 1:
                        backoff_time = 0.1 * (attempt + 1)  # 0.1s, 0.2s, 0.3s
                        print(f"⚠️  Rate Limited (429). Retrying in {backoff_time:.1f}s... ({attempt+1}/{max_retries})")
                        time.sleep(backoff_time)
                        continue
                    else:
                        print(f"❌ Rate Limited (429). Max retries ({max_retries}) exceeded.")
                        return False, None
                    
                else:
                    # Other HTTP errors - print details and fail
                    error_text = response.text[:200]  # Limit error text length
                    print(f"❌ Jito Error {response.status_code} (Attempt {attempt+1}): {error_text}")
                    return False, None
                    
            except requests.exceptions.Timeout:
                print(f"⚠️  Request Timeout (Attempt {attempt+1}/{max_retries})")
                if attempt < max_retries - 1:
                    time.sleep(0.1 * (attempt + 1))
                    continue
                return False, None
                
            except requests.exceptions.RequestException as e:
                print(f"⚠️  Connection Error (Attempt {attempt+1}/{max_retries}): {e}")
                if attempt < max_retries - 1:
                    time.sleep(0.1 * (attempt + 1))
                    continue
                return False, None
                
            except Exception as e:
                print(f"⚠️  Unexpected Error (Attempt {attempt+1}/{max_retries}): {e}")
                import traceback
                traceback.print_exc()
                return False, None
                
        print(f"❌ Failed to send bundle after {max_retries} attempts")
        return False, None
    
    def create_sell_bundle(self, mint_address: str) -> tuple[bool, str | None]:
        """
        Create and send a sell bundle to dump 100% of tokens.
        
        Args:
            mint_address: Token mint address to sell
            
        Returns:
            Tuple of (success: bool, bundle_id: str | None)
        """
        from datetime import datetime
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"[{timestamp}] 🚨 Creating SELL bundle for {mint_address[:8]}...")
        
        try:
            # Get sell transaction from PumpPortal
            sell_tx_bytes = PumpPortalManager.get_sell_transaction(mint_address)
            
            if not sell_tx_bytes:
                print(f"[{timestamp}] ❌ Failed to build sell transaction")
                return False, None
            
            # Sign and send the sell bundle
            success, bundle_id = self.sign_and_bundle(sell_tx_bytes)
            return success, bundle_id
            
        except Exception as e:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ⚠️  Error creating sell bundle: {e}")
            import traceback
            traceback.print_exc()
            return False, None

