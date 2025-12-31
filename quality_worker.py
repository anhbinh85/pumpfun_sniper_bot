"""Quality worker for processing mature tokens in Scenario 1."""
import time
import threading
from datetime import datetime
from typing import Optional
from config import Config
from database_manager import DatabaseManager
from moralis_client import MoralisClient
from dexscreener_client import DexScreenerClient
from jito_manager import JitoManager
from pumpportal_manager import PumpPortalManager
from telegram_notifier import TelegramNotifier


class QualityWorker:
    """Background worker that processes mature tokens for quality-based buying."""
    
    def __init__(self, db_manager: DatabaseManager, jito_manager: JitoManager):
        """
        Initialize quality worker.
        
        Args:
            db_manager: DatabaseManager instance
            jito_manager: JitoManager instance for executing buys
        """
        self.db_manager = db_manager
        self.jito_manager = jito_manager
        self.running = False
        self.thread: Optional[threading.Thread] = None
        self.check_interval = 10  # Check for mature tokens every 10 seconds
    
    def start(self):
        """Start the quality worker thread."""
        if self.running:
            return
        
        self.running = True
        self.thread = threading.Thread(target=self._worker_loop, daemon=True)
        self.thread.start()
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"[{timestamp}] ✅ Quality Worker started (Scenario 1)")
    
    def stop(self):
        """Stop the quality worker thread."""
        self.running = False
        if self.thread:
            self.thread.join(timeout=5)
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"[{timestamp}] 🛑 Quality Worker stopped")
    
    def _worker_loop(self):
        """Main worker loop that processes mature tokens."""
        while self.running:
            try:
                # Get mature pending tokens
                mature_tokens = self.db_manager.get_mature_pending_tokens(Config.WAIT_TIME_SECONDS)
                
                if mature_tokens:
                    timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                    print(f"[{timestamp}] 🔍 Quality Worker: Found {len(mature_tokens)} mature token(s)")
                
                # Process each mature token
                for token_record in mature_tokens:
                    if not self.running:
                        break
                    
                    self._process_token(token_record)
                    
                    # Small delay between tokens to avoid overwhelming APIs
                    time.sleep(1)
                
                # Wait before next check
                time.sleep(self.check_interval)
                
            except Exception as e:
                timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                print(f"[{timestamp}] ⚠️  Error in quality worker loop: {e}")
                import traceback
                traceback.print_exc()
                time.sleep(self.check_interval)
    
    def _process_token(self, token_record: dict):
        """
        Process a single mature token: verify quality and buy if passes filters.
        
        Args:
            token_record: Dictionary containing token data from database
        """
        mint = token_record["mint"]
        bonding_curve = token_record["bonding_curve"]
        token_data = token_record["token_data"]
        
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"\n[{timestamp}] {'='*60}")
        print(f"[{timestamp}] 🎯 QUALITY CHECK: {mint[:8]}...")
        print(f"[{timestamp}] {'='*60}")
        
        # Step 1: Get token stats from Moralis
        stats = MoralisClient.get_token_stats(mint)
        
        if stats is None:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ⚠️  Token stats unavailable - REJECTING")
            print(f"[{timestamp}]    Token may be too new or API unavailable")
            self.db_manager.update_status(mint, "REJECTED")
            return
        
        # Extract metrics from Moralis
        security_score = stats.get("security_score", 0)
        experienced_net_buyers_change = stats.get("experienced_net_buyers_change", {})
        holders_change = stats.get("holders_change", {})
        links = stats.get("links", {})
        
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"[{timestamp}] 📊 Quality Metrics:")
        print(f"[{timestamp}]    Security Score: {security_score}/100 (Required: {Config.MIN_QUALITY_SCORE})")
        
        # Filter 1: Security Score (REJECT IMMEDIATELY if too low)
        if security_score < Config.MIN_QUALITY_SCORE:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ❌ REJECTED: Security score too low ({security_score} < {Config.MIN_QUALITY_SCORE})")
            self.db_manager.update_status(mint, "REJECTED")
            return
        
        # Filter 2: Experienced Net Buyers (1h) - Log only, don't reject
        experienced_net_buyers_1h = experienced_net_buyers_change.get("1h", 0) if isinstance(experienced_net_buyers_change, dict) else 0
        if experienced_net_buyers_1h is not None:
            try:
                experienced_net_buyers_1h = int(experienced_net_buyers_1h)
            except (ValueError, TypeError):
                experienced_net_buyers_1h = 0
            
            if experienced_net_buyers_1h <= 0:
                timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                print(f"[{timestamp}] ⚠️  Experienced Net Buyers (1h): {experienced_net_buyers_1h} (should be > 0)")
                # Note: We don't reject here, just log it
            else:
                timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                print(f"[{timestamp}] ✅ Experienced Net Buyers (1h): {experienced_net_buyers_1h}")
        
        # Step 2: Link Verification (DexScreener FIRST, then Moralis fallback)
        has_links = False
        link_source = "None"
        
        # Check DexScreener FIRST (Primary source)
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"[{timestamp}] 🔍 Checking DexScreener for social links...")
        
        dex_profile = DexScreenerClient.get_token_profile(mint)
        
        if dex_profile:
            websites = dex_profile.get("websites", [])
            socials = dex_profile.get("socials", [])
            
            # Check if we have any links (websites or any socials)
            has_any_links = len(websites) > 0 or len(socials) > 0
            
            if has_any_links:
                has_links = True
                link_source = "DexScreener"
                timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                print(f"[{timestamp}] ✅ Social links found (DexScreener)")
                if websites:
                    print(f"[{timestamp}]    Websites: {', '.join(websites[:3])}")
                if socials:
                    # Extract URLs from socials (handle both dict and string formats)
                    social_urls = []
                    for s in socials[:3]:
                        if isinstance(s, dict):
                            social_urls.append(s.get("url", ""))
                        elif isinstance(s, str):
                            social_urls.append(s)
                    if social_urls:
                        print(f"[{timestamp}]    Socials: {', '.join(social_urls)}")
            else:
                timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                print(f"[{timestamp}] ⚠️  DexScreener has no links, checking Moralis fallback...")
        else:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ⚠️  DexScreener API unavailable, checking Moralis fallback...")
        
        # Fallback to Moralis if DexScreener has no links
        if not has_links:
            moralis_has_links = bool(
                (links.get("twitter") if isinstance(links, dict) else None) or
                (links.get("telegram") if isinstance(links, dict) else None) or
                (links.get("website") if isinstance(links, dict) else None) or
                (links.get("discord") if isinstance(links, dict) else None)
            )
            
            if moralis_has_links:
                has_links = True
                link_source = "Moralis"
                timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                print(f"[{timestamp}] ✅ Social links found (Moralis fallback)")
                if isinstance(links, dict):
                    if links.get("twitter"):
                        print(f"[{timestamp}]    Twitter: {links.get('twitter')}")
                    if links.get("telegram"):
                        print(f"[{timestamp}]    Telegram: {links.get('telegram')}")
                    if links.get("website"):
                        print(f"[{timestamp}]    Website: {links.get('website')}")
            else:
                timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                print(f"[{timestamp}] ⚠️  Moralis also has no social links")
        
        # Step 3: Final Decision on Links
        if not has_links:
            # No links found from any source
            if Config.ALLOW_NO_LINKS_IF_HIGH_SCORE and security_score > 90:
                timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                print(f"[{timestamp}] ⚠️  No links found from any source, but security score ({security_score}) > 90 - ALLOWING")
                # Set link_source for notification (even though no links, we're allowing due to high score)
                link_source = "High Score Exception"
            else:
                timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                print(f"[{timestamp}] ❌ REJECTED: No social links found (checked DexScreener + Moralis)")
                if Config.ALLOW_NO_LINKS_IF_HIGH_SCORE:
                    print(f"[{timestamp}]    (Security score {security_score} <= 90, requires links)")
                self.db_manager.update_status(mint, "REJECTED")
                return
        
        # All filters passed - Notify and Execute Buy
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"[{timestamp}] {'='*60}")
        print(f"[{timestamp}] ✅ QUALITY CHECK PASSED - Executing Buy")
        print(f"[{timestamp}] {'='*60}")
        
        # Notify Telegram that quality filters passed
        TelegramNotifier.notify_quality_filters_passed(mint, security_score, link_source)
        
        # Build and send buy transaction
        buy_tx_bytes = PumpPortalManager.get_buy_transaction(mint)
        
        if not buy_tx_bytes:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            reason = "Failed to build buy transaction"
            print(f"[{timestamp}] ❌ {reason}")
            TelegramNotifier.notify_buy_failed(mint, reason)
            self.db_manager.update_status(mint, "REJECTED")
            return
        
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"[{timestamp}] ✅ Transaction built successfully")
        
        # Send buy bundle
        success, bundle_id = self.jito_manager.sign_and_bundle(buy_tx_bytes)
        
        if success:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"\n[{timestamp}] {'='*60}")
            print(f"[{timestamp}] ✅ BUY EXECUTED SUCCESSFULLY!")
            print(f"[{timestamp}] 📊 Monitor: https://photon-sol.tinyastro.io/en/lp/{mint}")
            print(f"[{timestamp}] {'='*60}\n")
            
            # Update status to PROCESSED
            self.db_manager.update_status(mint, "PROCESSED")
            
            # Notify Telegram
            TelegramNotifier.notify_buy_success(mint, bundle_id)
        else:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            reason = "Bundle submission failed"
            print(f"[{timestamp}] ❌ {reason}")
            TelegramNotifier.notify_buy_failed(mint, reason)
            self.db_manager.update_status(mint, "REJECTED")

