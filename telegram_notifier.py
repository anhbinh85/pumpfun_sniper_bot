"""Telegram notification module."""
import requests
from typing import Optional
from config import Config
from datetime import datetime


class TelegramNotifier:
    """Send notifications to Telegram."""
    
    BASE_URL = "https://api.telegram.org/bot"
    
    @staticmethod
    def send_message(message: str) -> bool:
        """
        Send a message to Telegram.
        
        Args:
            message: Message text to send
            
        Returns:
            True if successful, False otherwise
        """
        if not Config.TELEGRAM_BOT_TOKEN or not Config.TELEGRAM_CHAT_ID:
            return False
        
        try:
            url = f"{TelegramNotifier.BASE_URL}{Config.TELEGRAM_BOT_TOKEN}/sendMessage"
            payload = {
                "chat_id": Config.TELEGRAM_CHAT_ID,
                "text": message,
                "parse_mode": "HTML"
            }
            
            response = requests.post(url, json=payload, timeout=5)
            response.raise_for_status()
            return True
            
        except Exception as e:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ⚠️  Telegram notification failed: {e}")
            return False
    
    @staticmethod
    def notify_token_passed_filter(mint_address: str, dev_spend: float) -> None:
        """Notify when token passes filter."""
        message = (
            f"🎯 <b>Token Passed Filter</b>\n\n"
            f"📍 Mint: <code>{mint_address}</code>\n"
            f"💰 Dev Spend: {dev_spend:.6f} SOL\n"
            f"⏰ {datetime.now().strftime('%H:%M:%S')}"
        )
        TelegramNotifier.send_message(message)
    
    @staticmethod
    def notify_quality_filters_passed(mint_address: str, security_score: int, link_source: str) -> None:
        """Notify when token passes all quality filters (score and links)."""
        message = (
            f"✅ <b>Quality Filters Passed - Executing Buy</b>\n\n"
            f"📍 Mint: <code>{mint_address}</code>\n"
            f"📊 Security Score: {security_score}/100\n"
            f"🔗 Links Source: {link_source}\n"
            f"🚀 Preparing to execute buy transaction...\n"
            f"⏰ {datetime.now().strftime('%H:%M:%S')}"
        )
        TelegramNotifier.send_message(message)
    
    @staticmethod
    def notify_buy_success(mint_address: str, bundle_id: Optional[str] = None) -> None:
        """Notify when buy is successful."""
        bundle_info = f"\n📦 Bundle ID: <code>{bundle_id}</code>" if bundle_id else ""
        message = (
            f"✅ <b>Buy Executed Successfully!</b>\n\n"
            f"📍 Mint: <code>{mint_address}</code>\n"
            f"🔗 <a href='https://photon-sol.tinyastro.io/en/lp/{mint_address}'>View on Photon</a>"
            f"{bundle_info}\n"
            f"⏰ {datetime.now().strftime('%H:%M:%S')}"
        )
        TelegramNotifier.send_message(message)
    
    @staticmethod
    def notify_buy_failed(mint_address: str, reason: str) -> None:
        """Notify when buy fails."""
        message = (
            f"❌ <b>Buy Failed</b>\n\n"
            f"📍 Mint: <code>{mint_address}</code>\n"
            f"⚠️  Reason: {reason}\n"
            f"⏰ {datetime.now().strftime('%H:%M:%S')}"
        )
        TelegramNotifier.send_message(message)
    
    @staticmethod
    def notify_scam_detected(mint_address: str, reason: str = "No social links found") -> None:
        """Notify when scam is detected and sell is triggered."""
        message = (
            f"🚨 <b>SCAM DETECTED - Emergency Sell Triggered</b>\n\n"
            f"📍 Mint: <code>{mint_address}</code>\n"
            f"⚠️  Reason: {reason}\n"
            f"🔄 Attempting to sell 100% of tokens...\n"
            f"⏰ {datetime.now().strftime('%H:%M:%S')}"
        )
        TelegramNotifier.send_message(message)
    
    @staticmethod
    def notify_sell_success(mint_address: str, bundle_id: Optional[str] = None) -> None:
        """Notify when sell is successful."""
        bundle_info = f"\n📦 Bundle ID: <code>{bundle_id}</code>" if bundle_id else ""
        message = (
            f"✅ <b>Emergency Sell Executed Successfully!</b>\n\n"
            f"📍 Mint: <code>{mint_address}</code>\n"
            f"💰 Sold 100% of tokens (cut losses)\n"
            f"🔗 <a href='https://photon-sol.tinyastro.io/en/lp/{mint_address}'>View on Photon</a>"
            f"{bundle_info}\n"
            f"⏰ {datetime.now().strftime('%H:%M:%S')}"
        )
        TelegramNotifier.send_message(message)

