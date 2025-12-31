"""Filter module for checking token liquidity before trading."""
from datetime import datetime
from config import Config
from typing import Dict


def check_dev_spend_range(token_data: Dict) -> bool:
    """
    Ultra-fast local filter: Check if dev_spend is within MIN_DEV_SPEND and MAX_DEV_SPEND range.
    
    This is a blocking filter that runs immediately without any external API calls.
    
    Args:
        token_data: Full token data dictionary from PumpPortal WebSocket message
        
    Returns:
        True if MIN_DEV_SPEND <= dev_spend <= MAX_DEV_SPEND, False otherwise
    """
    timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
    
    try:
        dev_spend = token_data.get("solAmount", 0)
        mint = token_data.get("mint", "Unknown")
        
        print(f"[{timestamp}] 🔍 ULTRA-FAST FILTER: Checking dev spend range")
        print(f"[{timestamp}]    Dev Spend: {dev_spend:.6f} SOL")
        print(f"[{timestamp}]    Range: {Config.MIN_DEV_SPEND:.6f} - {Config.MAX_DEV_SPEND:.6f} SOL")
        
        if dev_spend < Config.MIN_DEV_SPEND:
            print(f"[{timestamp}] ❌ FILTER FAILED: Dev spend too low ({dev_spend:.6f} < {Config.MIN_DEV_SPEND:.6f})")
            return False
        
        if dev_spend > Config.MAX_DEV_SPEND:
            print(f"[{timestamp}] ❌ FILTER FAILED: Dev spend too high ({dev_spend:.6f} > {Config.MAX_DEV_SPEND:.6f})")
            return False
        
        print(f"[{timestamp}] ✅ FILTER PASSED: Dev spend in range ({Config.MIN_DEV_SPEND:.6f} <= {dev_spend:.6f} <= {Config.MAX_DEV_SPEND:.6f})")
        return True
        
    except Exception as e:
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"[{timestamp}] ⚠️  FILTER ERROR: {e}")
        return False


def check_liquidity(token_data: Dict) -> bool:
    """
    Check if the dev has sufficient "skin in the game" for a Pump.fun token.
    
    Uses the WebSocket payload data directly to avoid RPC latency.
    Filters based on solAmount (dev's initial buy) NOT vSolInBondingCurve.
    
    Why solAmount?
    - vSolInBondingCurve includes ~30 SOL virtual liquidity (always high)
    - solAmount = actual money dev spent (true "skin in the game")
    - MIN_LIQUIDITY_SOL should be compared against dev spend, not total pool
    
    Args:
        token_data: Full token data dictionary from PumpPortal WebSocket message
        
    Returns:
        True if dev spend >= MIN_LIQUIDITY_SOL (or check is disabled), False otherwise
    """
    timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
    
    # Speed Mode: Skip liquidity check if MIN_LIQUIDITY_SOL is 0
    if Config.MIN_LIQUIDITY_SOL == 0:
        print(f"[{timestamp}] ⚡ Speed Mode: Liquidity check disabled (MIN_LIQUIDITY_SOL=0)")
        return True
    
    mint = token_data.get("mint", "Unknown")
    
    print(f"[{timestamp}] 🔍 FILTER: Starting liquidity check (Zero Latency Mode)")
    print(f"[{timestamp}] 📋 Filter Config: MIN_LIQUIDITY_SOL = {Config.MIN_LIQUIDITY_SOL} SOL")
    print(f"[{timestamp}] ⚡ Using WebSocket payload data (no RPC call)")
    
    try:
        # Extract Dev Spend from WebSocket payload
        # solAmount = How much the dev bought (skin in the game)
        # This is the correct metric to filter on, not vSolInBondingCurve
        # (vSolInBondingCurve includes ~30 SOL virtual liquidity, so it's always high)
        dev_spend = token_data.get("solAmount", 0)
        
        # Additional metrics for logging/display only:
        # - vSolInBondingCurve: Total Virtual SOL (includes ~30 SOL virtual base)
        # - marketCapSol: Market cap in SOL
        total_liquidity = token_data.get("vSolInBondingCurve", 0)
        market_cap = token_data.get("marketCapSol", 0)
        
        print(f"[{timestamp}] 📊 Payload Data:")
        print(f"[{timestamp}]    💰 Dev Spend (solAmount): {dev_spend:.6f} SOL ⭐ (FILTER METRIC)")
        print(f"[{timestamp}]    💧 Total Pool (vSolInBondingCurve): {total_liquidity:.6f} SOL (info only)")
        print(f"[{timestamp}]    📈 Market Cap: {market_cap:.6f} SOL (info only)")
        
        # Compare Dev Spend with minimum requirement
        # CRITICAL: Only proceed if dev_spend >= MIN_LIQUIDITY_SOL
        # This ensures the dev has "skin in the game"
        print(f"[{timestamp}] 🔄 Comparing Dev Spend with minimum requirement...")
        print(f"[{timestamp}]    Dev Spend: {dev_spend:.6f} SOL")
        print(f"[{timestamp}]    Required: {Config.MIN_LIQUIDITY_SOL:.6f} SOL")
        
        if dev_spend < Config.MIN_LIQUIDITY_SOL:
            diff = Config.MIN_LIQUIDITY_SOL - dev_spend
            print(f"[{timestamp}] {'='*60}")
            print(f"[{timestamp}] ❌ FILTER FAILED: Insufficient Dev Spend")
            print(f"[{timestamp}] {'='*60}")
            print(f"[{timestamp}] 📍 Token Mint: {mint}")
            print(f"[{timestamp}] 💰 Dev Spend (solAmount): {dev_spend:.6f} SOL")
            print(f"[{timestamp}] 💧 Total Pool (vSolInBondingCurve): {total_liquidity:.6f} SOL")
            print(f"[{timestamp}] 📊 Required Minimum Dev Spend: {Config.MIN_LIQUIDITY_SOL:.6f} SOL")
            print(f"[{timestamp}] 📉 Comparison: {dev_spend:.6f} SOL < {Config.MIN_LIQUIDITY_SOL:.6f} SOL")
            print(f"[{timestamp}] ⚠️  Shortfall: {diff:.6f} SOL")
            print(f"[{timestamp}] 🛑 ABORTING TRADE (Dev has insufficient skin in the game)")
            print(f"[{timestamp}] {'='*60}")
            return False
        
        # dev_spend >= MIN_LIQUIDITY_SOL - proceed with trade
        print(f"[{timestamp}] ✅ FILTER PASSED: Sufficient Dev Spend")
        print(f"[{timestamp}]    {dev_spend:.6f} SOL >= {Config.MIN_LIQUIDITY_SOL:.6f} SOL")
        print(f"[{timestamp}] ⚡ Zero Latency: Used payload data (no RPC delay)")
        print(f"[{timestamp}] ✅ PROCEEDING WITH TRADE")
        return True
        
    except Exception as e:
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"[{timestamp}] ⚠️  FILTER ERROR: {e}")
        print(f"[{timestamp}] 🛑 ABORTING TRADE")
        import traceback
        traceback.print_exc()
        return False

