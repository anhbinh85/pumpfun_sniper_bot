"""Main orchestrator for the Solana sniper bot."""
import threading
import time
import concurrent.futures
from datetime import datetime
from typing import Optional
from config import Config
from filters import check_liquidity, check_dev_spend_range
from pumpportal_manager import PumpPortalManager
from jito_manager import JitoManager
from moralis_client import MoralisClient
from telegram_notifier import TelegramNotifier
from database_manager import DatabaseManager
from quality_worker import QualityWorker
from dexscreener_worker import DexScreenerWorker


class SniperBot:
    """Main bot orchestrator."""
    
    def __init__(self):
        """Initialize the sniper bot."""
        self.jito_manager = JitoManager()
        self.pumpportal_manager = PumpPortalManager(self._on_token_created_sync)
        self.running = False
        
        # Initialize Scenario 1 & 2 components (only if enabled)
        self.db_manager: Optional[DatabaseManager] = None
        self.quality_worker: Optional[QualityWorker] = None
        self.dexscreener_worker: Optional[DexScreenerWorker] = None
        
        if Config.SCENARIO == 1:
            self.db_manager = DatabaseManager()
            self.quality_worker = QualityWorker(self.db_manager, self.jito_manager)
        elif Config.SCENARIO == 2:
            self.db_manager = DatabaseManager()
            self.dexscreener_worker = DexScreenerWorker(self.db_manager, self.jito_manager)
    
    def _on_token_created_sync(self, mint_address: str, bonding_curve_address: str, token_data: dict):
        """Synchronous handler for token creation events."""
        # Run in thread pool to avoid blocking WebSocket
        with concurrent.futures.ThreadPoolExecutor() as executor:
            future = executor.submit(
                self.handle_token_created, mint_address, bonding_curve_address, token_data
            )
            future.result()  # Wait for completion
    
    def _verify_and_sell_if_scam(self, mint_address: str) -> None:
        """
        Background verification task: Check token with Moralis API and sell if scam.
        
        This runs in a separate thread after the buy bundle is sent.
        """
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"[{timestamp}] 🔍 Background verification started for {mint_address[:8]}...")
        
        # Step 3: Verify with Moralis API
        verification_result = MoralisClient.verify_token(mint_address)
        
        if verification_result is None:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ⚠️  Verification failed or API unavailable, skipping safety net")
            return
        
        # Handle case where token is not indexed (404) - treat as unverified
        if verification_result.get("error") == "Token not indexed in Moralis yet":
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ⚠️  Token not indexed yet - treating as unverified for safety")
            verification_result["verified"] = False
        
        # Step 4: Safety Net Decision
        if not verification_result.get("verified", False):
            # NO LINKS FOUND - SCAM DETECTED
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] 🚨 SCAM DETECTED: No Socials - Triggering emergency sell")
            
            # Determine reason for scam detection
            error_reason = verification_result.get("error", "No social links found")
            if error_reason == "Token not indexed in Moralis yet":
                reason = "Token not indexed in Moralis (no social links available)"
            else:
                reason = "No social links found (Twitter/Telegram/Website)"
            
            # Notify Telegram about scam detection
            TelegramNotifier.notify_scam_detected(mint_address, reason)
            
            # Retry loop for sell (in case buy hasn't confirmed yet)
            max_retries = 3
            for attempt in range(max_retries):
                timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                print(f"[{timestamp}] 🚨 Attempting emergency sell (Attempt {attempt + 1}/{max_retries})...")
                
                sell_success, sell_bundle_id = self.jito_manager.create_sell_bundle(mint_address)
                
                if sell_success:
                    timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                    print(f"[{timestamp}] ✅ Emergency sell executed successfully")
                    # Notify Telegram about successful sell
                    TelegramNotifier.notify_sell_success(mint_address, sell_bundle_id)
                    return
                else:
                    if attempt < max_retries - 1:
                        time.sleep(1)  # Wait 1 second before retry
                    else:
                        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                        print(f"[{timestamp}] ❌ Emergency sell failed after {max_retries} attempts")
        else:
            # LINKS FOUND - VERIFIED
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ✅ VERIFIED: Socials Found - Token appears legitimate")
            print(f"[{timestamp}] 💡 Suggestion: Consider holding this position")
    
    def handle_token_created(self, mint_address: str, bonding_curve_address: str, token_data: dict):
        """
        Handle new token creation event - branches based on SCENARIO.
        
        Args:
            mint_address: Token mint address
            bonding_curve_address: Bonding curve account address
            token_data: Full token data from WebSocket payload
        """
        # Branch based on SCENARIO
        if Config.SCENARIO == 0:
            self._handle_scenario_0(mint_address, bonding_curve_address, token_data)
        elif Config.SCENARIO == 1:
            self._handle_scenario_1(mint_address, bonding_curve_address, token_data)
        elif Config.SCENARIO == 2:
            self._handle_scenario_2(mint_address, bonding_curve_address, token_data)
        else:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ⚠️  Invalid SCENARIO: {Config.SCENARIO}")
    
    def _handle_scenario_0(self, mint_address: str, bonding_curve_address: str, token_data: dict):
        """
        Scenario 0: Hybrid Mode (Buy First, Check Later).
        
        Args:
            mint_address: Token mint address
            bonding_curve_address: Bonding curve account address
            token_data: Full token data from WebSocket payload
        """
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"\n[{timestamp}] {'='*60}")
        print(f"[{timestamp}] 🎯 PROCESSING TOKEN (Scenario 0: Hybrid Mode)")
        print(f"[{timestamp}] {'='*60}")
        print(f"[{timestamp}] 📍 Mint Address: {mint_address}")
        print(f"[{timestamp}] 📍 Bonding Curve (PumpPortal): {bonding_curve_address}")
        
        # Step 1: Ultra-Fast Local Filter (Blocking)
        dev_spend = token_data.get("solAmount", 0)
        print(f"[{timestamp}] {'='*60}")
        print(f"[{timestamp}] ⚡ STEP 1: ULTRA-FAST LOCAL FILTER")
        print(f"[{timestamp}] {'='*60}")
        
        if not check_dev_spend_range(token_data):
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ❌ TRADE ABORTED: Dev spend outside range")
            print(f"[{timestamp}] {'='*60}\n")
            return
        
        # Filter passed - notify Telegram
        TelegramNotifier.notify_token_passed_filter(mint_address, dev_spend)
        
        # Step 2: Instant Buy (Snipe) - MUST happen immediately
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"[{timestamp}] {'='*60}")
        print(f"[{timestamp}] 🚀 STEP 2: INSTANT BUY (SNIPE)")
        print(f"[{timestamp}] {'='*60}")
        
        buy_tx_bytes = PumpPortalManager.get_buy_transaction(mint_address)
        
        if not buy_tx_bytes:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            reason = "Failed to build buy transaction"
            print(f"[{timestamp}] ❌ {reason}")
            TelegramNotifier.notify_buy_failed(mint_address, reason)
            return
        
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"[{timestamp}] ✅ Transaction built successfully")
        
        # Send buy bundle immediately
        success, bundle_id = self.jito_manager.sign_and_bundle(buy_tx_bytes)
        
        if success:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"\n[{timestamp}] {'='*60}")
            print(f"[{timestamp}] ✅ BUY EXECUTED SUCCESSFULLY!")
            print(f"[{timestamp}] 📊 Monitor: https://photon-sol.tinyastro.io/en/lp/{mint_address}")
            print(f"[{timestamp}] {'='*60}\n")
            
            # Notify Telegram of successful buy
            TelegramNotifier.notify_buy_success(mint_address, bundle_id)
            
            # Step 3: Background Verification (Async) - Spawn immediately after buy
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] 🔄 Spawning background verification task...")
            
            verification_thread = threading.Thread(
                target=self._verify_and_sell_if_scam,
                args=(mint_address,),
                daemon=True
            )
            verification_thread.start()
            
        else:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            reason = "Bundle submission failed"
            print(f"[{timestamp}] ❌ {reason}")
            TelegramNotifier.notify_buy_failed(mint_address, reason)
    
    def _handle_scenario_1(self, mint_address: str, bonding_curve_address: str, token_data: dict):
        """
        Scenario 1: Quality Mode (Wait -> Check -> Buy).
        
        Args:
            mint_address: Token mint address
            bonding_curve_address: Bonding curve account address
            token_data: Full token data from WebSocket payload
        """
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"\n[{timestamp}] {'='*60}")
        print(f"[{timestamp}] 🎯 PROCESSING TOKEN (Scenario 1: Quality Mode)")
        print(f"[{timestamp}] {'='*60}")
        print(f"[{timestamp}] 📍 Mint Address: {mint_address}")
        print(f"[{timestamp}] 📍 Bonding Curve (PumpPortal): {bonding_curve_address}")
        
        # Step 1: Ultra-Fast Local Filter (Blocking) - Same as Scenario 0
        dev_spend = token_data.get("solAmount", 0)
        print(f"[{timestamp}] {'='*60}")
        print(f"[{timestamp}] ⚡ STEP 1: ULTRA-FAST LOCAL FILTER")
        print(f"[{timestamp}] {'='*60}")
        
        if not check_dev_spend_range(token_data):
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ❌ TRADE ABORTED: Dev spend outside range")
            print(f"[{timestamp}] {'='*60}\n")
            return
        
        # Filter passed - notify Telegram
        TelegramNotifier.notify_token_passed_filter(mint_address, dev_spend)
        
        # Step 2: Save to Database for Maturation (Do NOT buy immediately)
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"[{timestamp}] {'='*60}")
        print(f"[{timestamp}] 💾 STEP 2: SAVE TO DATABASE (Maturation Period: {Config.WAIT_TIME_SECONDS}s)")
        print(f"[{timestamp}] {'='*60}")
        
        if self.db_manager is None:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ⚠️  Database manager not initialized!")
            return
        
        success = self.db_manager.add_token(mint_address, bonding_curve_address, token_data)
        
        if success:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] 💾 Token saved to DB for maturation...")
            print(f"[{timestamp}]    Will be processed after {Config.WAIT_TIME_SECONDS} seconds")
            print(f"[{timestamp}]    Quality Worker will verify and buy if quality checks pass")
            print(f"[{timestamp}] {'='*60}\n")
        else:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ⚠️  Failed to save token to database")
            print(f"[{timestamp}] {'='*60}\n")
    
    def _handle_scenario_2(self, mint_address: str, bonding_curve_address: str, token_data: dict):
        """
        Scenario 2: DexScreener Mode (Wait -> Check DexScreener -> Twitter + Groq Analysis -> Buy if recommended).
        
        Args:
            mint_address: Token mint address
            bonding_curve_address: Bonding curve account address
            token_data: Full token data from WebSocket payload
        """
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"\n[{timestamp}] {'='*60}")
        print(f"[{timestamp}] 🎯 PROCESSING TOKEN (Scenario 2: DexScreener Mode)")
        print(f"[{timestamp}] {'='*60}")
        print(f"[{timestamp}] 📍 Mint Address: {mint_address}")
        print(f"[{timestamp}] 📍 Bonding Curve (PumpPortal): {bonding_curve_address}")
        
        # Step 1: Ultra-Fast Local Filter (Blocking) - Same as Scenario 0/1
        dev_spend = token_data.get("solAmount", 0)
        print(f"[{timestamp}] {'='*60}")
        print(f"[{timestamp}] ⚡ STEP 1: ULTRA-FAST LOCAL FILTER")
        print(f"[{timestamp}] {'='*60}")
        
        if not check_dev_spend_range(token_data):
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ❌ TRADE ABORTED: Dev spend outside range")
            print(f"[{timestamp}] {'='*60}\n")
            return
        
        # Note: No Telegram notification for dev spend filter pass (to avoid spamming)
        # Notification will be sent when both website and Twitter URLs are found in dexscreener_worker
        
        # Step 2: Save to Database for Maturation (Do NOT buy immediately)
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"[{timestamp}] {'='*60}")
        print(f"[{timestamp}] 💾 STEP 2: SAVE TO DATABASE (Maturation Period: {Config.WAIT_TIME_SECONDS}s)")
        print(f"[{timestamp}] {'='*60}")
        
        if self.db_manager is None:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ⚠️  Database manager not initialized!")
            return
        
        success = self.db_manager.add_token(mint_address, bonding_curve_address, token_data)
        
        if success:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] 💾 Token saved to DB for maturation...")
            print(f"[{timestamp}]    Will be processed after {Config.WAIT_TIME_SECONDS} seconds")
            print(f"[{timestamp}]    DexScreener Worker will check for website & Twitter, then buy if both found")
            print(f"[{timestamp}] {'='*60}\n")
        else:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ⚠️  Failed to save token to database")
            print(f"[{timestamp}] {'='*60}\n")
    
    def run(self):
        """Start the bot."""
        scenario_names = {
            0: "Hybrid Mode (Buy First, Check Later)",
            1: "Quality Mode (Wait -> Check -> Buy with Moralis & DexScreener)",
            2: "DexScreener Mode (Wait -> Check DexScreener -> Buy if both website & Twitter found)"
        }
        scenario_name = scenario_names.get(Config.SCENARIO, f"Unknown Scenario {Config.SCENARIO}")
        
        print("\n" + "="*60)
        print("🤖 Solana Sniper Bot - Headless Mode")
        print("="*60)
        print(f"🎯 Scenario: {Config.SCENARIO} - {scenario_name}")
        print(f"💰 Trade Amount: {Config.TRADE_AMOUNT_SOL} SOL")
        print(f"💸 Jito Tip: {Config.JITO_TIP_SOL} SOL")
        print(f"🔍 Dev Spend Range: {Config.MIN_DEV_SPEND} - {Config.MAX_DEV_SPEND} SOL")
        print(f"📉 Slippage: {Config.SLIPPAGE_PCT}%")
        
        if Config.SCENARIO == 1:
            print(f"⏳ Maturation Period: {Config.WAIT_TIME_SECONDS} seconds")
            print(f"📊 Min Quality Score: {Config.MIN_QUALITY_SCORE}/100")
            print(f"🔗 Allow No Links if High Score: {Config.ALLOW_NO_LINKS_IF_HIGH_SCORE}")
        elif Config.SCENARIO == 2:
            print(f"⏳ Maturation Period: {Config.WAIT_TIME_SECONDS} seconds")
            print(f"🔗 Required Links: Website AND Twitter (both required)")
        
        if Config.MORALIS_API_KEY:
            print(f"✅ Moralis API: Configured")
        if Config.TELEGRAM_BOT_TOKEN and Config.TELEGRAM_CHAT_ID:
            print(f"✅ Telegram Notifications: Enabled")
        print("="*60 + "\n")
        
        self.running = True
        
        # Start Quality Worker if Scenario 1
        if Config.SCENARIO == 1 and self.quality_worker:
            self.quality_worker.start()
        elif Config.SCENARIO == 2 and self.dexscreener_worker:
            self.dexscreener_worker.start()
        
        # Run WebSocket listener in a separate thread (it's blocking)
        ws_thread = threading.Thread(
            target=self.pumpportal_manager.start_listener,
            daemon=True
        )
        ws_thread.start()
        
        # Keep main thread alive
        try:
            while self.running:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n🛑 Shutting down bot...")
            self.stop()
    
    def stop(self):
        """Stop the bot."""
        self.running = False
        
        # Stop workers
        if self.quality_worker:
            self.quality_worker.stop()
        if self.dexscreener_worker:
            self.dexscreener_worker.stop()
        
        self.pumpportal_manager.stop()


def main():
    """Main entry point."""
    bot = SniperBot()
    bot.run()


if __name__ == "__main__":
    main()
