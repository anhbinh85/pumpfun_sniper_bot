"""DexScreener worker for processing mature tokens in Scenario 2."""
import time
import threading
from datetime import datetime
from typing import Optional, Dict, List
from config import Config
from database_manager import DatabaseManager
from dexscreener_client import DexScreenerClient
from jito_manager import JitoManager
from pumpportal_manager import PumpPortalManager
from telegram_notifier import TelegramNotifier
from twitter_kaito_client import TwitterKaitoClient
from groq_client import GroqClient


class DexScreenerWorker:
    """Background worker that processes mature tokens for DexScreener-based buying (Scenario 2)."""
    
    def __init__(self, db_manager: DatabaseManager, jito_manager: JitoManager):
        """
        Initialize DexScreener worker.
        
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
        """Start the DexScreener worker thread."""
        if self.running:
            return
        
        self.running = True
        self.thread = threading.Thread(target=self._worker_loop, daemon=True)
        self.thread.start()
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"[{timestamp}] ✅ DexScreener Worker started (Scenario 2)")
    
    def stop(self):
        """Stop the DexScreener worker thread."""
        self.running = False
        if self.thread:
            self.thread.join(timeout=5)
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"[{timestamp}] 🛑 DexScreener Worker stopped")
    
    def _worker_loop(self):
        """Main worker loop that processes mature tokens."""
        while self.running:
            try:
                # Get mature pending tokens
                mature_tokens = self.db_manager.get_mature_pending_tokens(Config.WAIT_TIME_SECONDS)
                
                if mature_tokens:
                    timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                    print(f"[{timestamp}] 🔍 DexScreener Worker: Found {len(mature_tokens)} mature token(s)")
                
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
                print(f"[{timestamp}] ⚠️  Error in DexScreener worker loop: {e}")
                import traceback
                traceback.print_exc()
                time.sleep(self.check_interval)
    
    def _process_token(self, token_record: dict):
        """
        Process a single mature token: check DexScreener for website and Twitter, buy if both found.
        
        Args:
            token_record: Dictionary containing token data from database
        """
        mint = token_record["mint"]
        bonding_curve = token_record["bonding_curve"]
        token_data = token_record["token_data"]
        
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"\n[{timestamp}] {'='*60}")
        print(f"[{timestamp}] 🎯 DEXSCREENER CHECK: {mint[:8]}...")
        print(f"[{timestamp}] {'='*60}")
        
        # Step 1: Get token profile from DexScreener
        dex_profile = DexScreenerClient.get_token_profile(mint)
        
        if dex_profile is None:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ⚠️  DexScreener profile unavailable - REJECTING")
            print(f"[{timestamp}]    Token may be too new or API unavailable")
            self.db_manager.update_status(mint, "REJECTED")
            return
        
        # Extract websites and socials
        websites = dex_profile.get("websites", [])
        socials = dex_profile.get("socials", [])
        
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"[{timestamp}] 📊 DexScreener Profile:")
        print(f"[{timestamp}]    Websites: {len(websites)} found")
        print(f"[{timestamp}]    Socials: {len(socials)} found")
        
        # Check for website (at least one required)
        has_website = len(websites) > 0
        
        # Check for Twitter (must have at least one Twitter URL)
        has_twitter = False
        twitter_url = None
        
        for social in socials:
            if isinstance(social, dict):
                social_type = social.get("type", "").lower()
                social_url = social.get("url", "").lower()
                # Check if it's Twitter (by type or URL pattern)
                if social_type == "twitter" or "twitter.com" in social_url or "x.com" in social_url:
                    has_twitter = True
                    twitter_url = social.get("url")  # Get original case URL
                    break
            elif isinstance(social, str):
                # Fallback: check URL pattern if social is a string
                if "twitter.com" in social.lower() or "x.com" in social.lower():
                    has_twitter = True
                    twitter_url = social
                    break
        
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"[{timestamp}] 🔍 Link Check:")
        print(f"[{timestamp}]    Website: {'✅ Found' if has_website else '❌ Missing'}")
        if websites:
            print(f"[{timestamp}]      URLs: {websites[:2]}")
        print(f"[{timestamp}]    Twitter: {'✅ Found' if has_twitter else '❌ Missing'}")
        if twitter_url:
            print(f"[{timestamp}]      URL: {twitter_url}")
        
        # Step 2: Decision - Both website AND Twitter required
        if not has_website:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ❌ REJECTED: No website URL found (required)")
            self.db_manager.update_status(mint, "REJECTED")
            return
        
        if not has_twitter:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ❌ REJECTED: No Twitter URL found (required)")
            self.db_manager.update_status(mint, "REJECTED")
            return
        
        # Both website and Twitter found - Continue to enhanced analysis
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"[{timestamp}] {'='*60}")
        print(f"[{timestamp}] ✅ DEXSCREENER CHECK PASSED - Both website and Twitter found")
        print(f"[{timestamp}] {'='*60}")
        print(f"[{timestamp}]    Website: {websites[0] if websites else 'N/A'}")
        print(f"[{timestamp}]    Twitter: {twitter_url}")
        
        # Notify Telegram - Token has both links (this is what user wants to be notified about)
        link_source = f"DexScreener (Website + Twitter)"
        TelegramNotifier.notify_quality_filters_passed(mint, 0, link_source)  # No security_score in scenario 2
        
        # Step 3: Twitter Kaito API Search
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"[{timestamp}] {'='*60}")
        print(f"[{timestamp}] 🔍 STEP 3: TWITTER KAITO API SEARCH")
        print(f"[{timestamp}] {'='*60}")
        
        twitter_results = TwitterKaitoClient.search_tweets_by_contract(mint)
        if not twitter_results:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ⚠️  Twitter search failed - REJECTING (fail-safe)")
            self.db_manager.update_status(mint, "REJECTED")
            return
        
        twitter_metrics = twitter_results.get("metrics", {})
        tweets = twitter_results.get("tweets", [])
        
        # Step 4: Fetch Market Data from DexScreener
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"[{timestamp}] {'='*60}")
        print(f"[{timestamp}] 📊 STEP 4: FETCH MARKET DATA")
        print(f"[{timestamp}] {'='*60}")
        
        market_data = DexScreenerClient.get_token_market_data(mint)
        # Extract token name from market data or DexScreener pair
        token_name = "Token"
        if market_data:
            token_name = market_data.get("tokenName") or market_data.get("tokenSymbol") or "Token"
        else:
            # Try to get from dex_profile if we have pair data (we'd need to modify get_token_profile to return it)
            # For now, use default or extract from website URL
            if websites:
                try:
                    domain = websites[0].replace("https://", "").replace("http://", "").split("/")[0]
                    token_name = domain.split(".")[0].replace("-", " ").title()
                except:
                    pass
        
        # Step 5: Groq Analysis Pipeline (if enabled)
        buy_tx_bytes = None
        
        if not Config.GROQ_ENABLED:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] {'='*60}")
            print(f"[{timestamp}] ⚠️  Groq analysis disabled - Proceeding to BUY")
            print(f"[{timestamp}] {'='*60}")
            # Skip Groq analysis, proceed directly to BUY
            buy_tx_bytes = PumpPortalManager.get_buy_transaction(mint)
        else:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] {'='*60}")
            print(f"[{timestamp}] 🤖 STEP 5: GROQ ANALYSIS PIPELINE")
            print(f"[{timestamp}] {'='*60}")
            
            # Run Groq analyses sequentially
            website_analysis = None
            if websites:
                website_analysis = GroqClient.analyze_website_quality(websites[0])
            
            sentiment_analysis = GroqClient.analyze_sentiment(tweets, token_name, market_data)
            trend_analysis = GroqClient.analyze_trend(tweets, token_name, market_data)
            
            # Final assessment
            final_assessment = GroqClient.final_assessment(
                website_analysis,
                sentiment_analysis,
                trend_analysis,
                twitter_metrics,
                token_name,
                market_data
            )
            
            # Step 6: Decision based on Groq recommendation
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] {'='*60}")
            print(f"[{timestamp}] 🎯 STEP 6: DECISION")
            print(f"[{timestamp}] {'='*60}")
            
            if not final_assessment or not final_assessment.get("analysis"):
                timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                print(f"[{timestamp}] ⚠️  Groq final assessment failed - REJECTING (fail-safe)")
                self.db_manager.update_status(mint, "REJECTED")
                return
            
            analysis = final_assessment["analysis"]
            recommendation = analysis.get("recommendation", "REJECT")
            confidence = analysis.get("confidence_score", 0)
            risk_level = analysis.get("risk_level", "HIGH")
            
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] 📊 Groq Assessment:")
            print(f"[{timestamp}]    Recommendation: {recommendation}")
            print(f"[{timestamp}]    Confidence: {confidence}/100")
            print(f"[{timestamp}]    Risk Level: {risk_level}")
            
            if recommendation != "BUY" or confidence < Config.GROQ_MIN_CONFIDENCE:
                timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                reason = f"Groq recommendation: {recommendation} (confidence: {confidence}, required: {Config.GROQ_MIN_CONFIDENCE})"
                print(f"[{timestamp}] ❌ REJECTED: {reason}")
                self.db_manager.update_status(mint, "REJECTED")
                return
            
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ✅ Groq recommendation: BUY (confidence: {confidence} >= {Config.GROQ_MIN_CONFIDENCE})")
            print(f"[{timestamp}]    Proceeding to execute BUY transaction...")
            
            # Build buy transaction (after Groq approval)
            buy_tx_bytes = PumpPortalManager.get_buy_transaction(mint)
        
        # Execute buy transaction (common code for both paths)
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
            print(f"[{timestamp}] ✅ BUY EXECUTED SUCCESSFULLY (Scenario 2)!")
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

