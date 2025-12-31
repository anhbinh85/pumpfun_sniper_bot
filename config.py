"""Configuration module for loading and type-casting environment variables."""
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Config:
    """Configuration class with type-casted environment variables."""
    
    # Wallet
    PRIVATE_KEY: str = os.getenv("PRIVATE_KEY", "")
    if not PRIVATE_KEY:
        raise ValueError("PRIVATE_KEY must be set in .env file")
    
    # RPC Configuration
    RPC_URL: str = os.getenv("RPC_URL", "https://api.mainnet-beta.solana.com")
    JITO_BLOCK_ENGINE_URL: str = os.getenv(
        "JITO_BLOCK_ENGINE_URL", 
        "https://mainnet.block-engine.jito.wtf/api/v1/bundles"
    )
    JITO_TIP_ACCOUNT: str = os.getenv(
        "JITO_TIP_ACCOUNT",
        "96gYZGLnJYVFmbjzopPSU6QiEV5fGqZNyN9nmNhvrZU5"
    )
    
    # Trading Configuration
    TRADE_AMOUNT_SOL: float = float(os.getenv("TRADE_AMOUNT_SOL", "0.1"))
    SLIPPAGE_PCT: float = float(os.getenv("SLIPPAGE_PCT", "1.0"))
    JITO_TIP_SOL: float = float(os.getenv("JITO_TIP_SOL", "0.001"))
    
    # Filter Configuration (Legacy - kept for backward compatibility)
    MIN_LIQUIDITY_SOL: float = float(os.getenv("MIN_LIQUIDITY_SOL", "0"))
    
    # Hybrid Execution Strategy Configuration
    MIN_DEV_SPEND: float = float(os.getenv("MIN_DEV_SPEND", "1.5"))
    MAX_DEV_SPEND: float = float(os.getenv("MAX_DEV_SPEND", "6.0"))
    
    # Moralis API Configuration
    MORALIS_API_KEY: str = os.getenv("MORALIS_API_KEY", "")
    
    # Telegram Configuration
    TELEGRAM_BOT_TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
    TELEGRAM_CHAT_ID: str = os.getenv("TELEGRAM_CHAT_ID", "")
    
    # Twitter Kaito API Configuration
    TWITTER_KAITO_API_KEY: str = os.getenv("TWITTER_KAITO_API_KEY", "")
    
    # Groq API Configuration
    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
    GROQ_ENABLED: bool = os.getenv("GROQ_ENABLED", "true").lower() == "true"
    GROQ_MODEL: str = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    GROQ_MIN_CONFIDENCE: int = int(os.getenv("GROQ_MIN_CONFIDENCE", "70"))
    GROQ_WEBSITE_WEIGHT: int = int(os.getenv("GROQ_WEBSITE_WEIGHT", "30"))
    GROQ_SENTIMENT_WEIGHT: int = int(os.getenv("GROQ_SENTIMENT_WEIGHT", "40"))
    GROQ_TREND_WEIGHT: int = int(os.getenv("GROQ_TREND_WEIGHT", "30"))
    
    # Dual-Strategy Configuration
    SCENARIO: int = int(os.getenv("SCENARIO", "1"))
    # 0 = Hybrid Mode (Buy First, Check Later)
    # 1 = Quality Mode (Wait -> Check -> Buy with Moralis & DexScreener)
    # 2 = DexScreener Mode (Wait -> Check DexScreener -> Twitter + Groq Analysis -> Buy if recommended)
    
    WAIT_TIME_SECONDS: int = int(os.getenv("WAIT_TIME_SECONDS", "120"))
    MIN_QUALITY_SCORE: int = int(os.getenv("MIN_QUALITY_SCORE", "50"))
    ALLOW_NO_LINKS_IF_HIGH_SCORE: bool = os.getenv("ALLOW_NO_LINKS_IF_HIGH_SCORE", "true").lower() in ("true", "1", "yes")
    USE_DEXSCREENER_FALLBACK: bool = os.getenv("USE_DEXSCREENER_FALLBACK", "true").lower() in ("true", "1", "yes")
    
    @classmethod
    def validate(cls):
        """Validate configuration values."""
        if cls.TRADE_AMOUNT_SOL <= 0:
            raise ValueError("TRADE_AMOUNT_SOL must be greater than 0")
        if cls.SLIPPAGE_PCT < 0 or cls.SLIPPAGE_PCT > 100:
            raise ValueError("SLIPPAGE_PCT must be between 0 and 100")
        if cls.JITO_TIP_SOL < 0:
            raise ValueError("JITO_TIP_SOL must be non-negative")
        if cls.MIN_LIQUIDITY_SOL < 0:
            raise ValueError("MIN_LIQUIDITY_SOL must be non-negative")
        if cls.MIN_DEV_SPEND < 0:
            raise ValueError("MIN_DEV_SPEND must be non-negative")
        if cls.MAX_DEV_SPEND < cls.MIN_DEV_SPEND:
            raise ValueError("MAX_DEV_SPEND must be >= MIN_DEV_SPEND")
        if cls.SCENARIO not in (0, 1, 2):
            raise ValueError("SCENARIO must be 0 (Hybrid), 1 (Quality), or 2 (DexScreener)")
        if cls.WAIT_TIME_SECONDS < 0:
            raise ValueError("WAIT_TIME_SECONDS must be non-negative")
        if cls.MIN_QUALITY_SCORE < 0 or cls.MIN_QUALITY_SCORE > 100:
            raise ValueError("MIN_QUALITY_SCORE must be between 0 and 100")


# Validate on import
Config.validate()

