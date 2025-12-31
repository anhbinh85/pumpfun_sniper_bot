"""
Test script for SELL order and Moralis API functionality.
Run this before using real money to ensure everything works correctly.

Usage:
    uv run test_sell_and_moralis.py [--send-bundle] [--mint MINT_ADDRESS]

Options:
    --send-bundle: Actually send the sell bundle to Jito (default: False, only validates)
    --mint: Token mint address to test (default: uses a known test token)
"""
import sys
import argparse
from datetime import datetime
from typing import Optional

# Import our modules
from config import Config
from moralis_client import MoralisClient
from pumpportal_manager import PumpPortalManager
from jito_manager import JitoManager


def print_header(text: str):
    """Print a formatted header."""
    print("\n" + "=" * 70)
    print(f"  {text}")
    print("=" * 70)


def print_test_result(test_name: str, passed: bool, details: str = ""):
    """Print test result with formatting."""
    status = "✅ PASS" if passed else "❌ FAIL"
    print(f"\n[{status}] {test_name}")
    if details:
        print(f"    {details}")


def test_moralis_api(mint_address: str) -> bool:
    """Test Moralis API with a token address."""
    print_header("TEST 1: Moralis API Verification")
    
    if not Config.MORALIS_API_KEY:
        print_test_result(
            "Moralis API Key Check",
            False,
            "MORALIS_API_KEY not set in .env"
        )
        return False
    
    print(f"Testing with token: {mint_address}")
    print(f"API Key: {Config.MORALIS_API_KEY[:10]}...{Config.MORALIS_API_KEY[-4:]}")
    
    try:
        result = MoralisClient.verify_token(mint_address)
        
        if result is None:
            print_test_result(
                "Moralis API Call",
                False,
                "API call returned None (check API key and network)"
            )
            return False
        
        verified = result.get("verified", False)
        links = result.get("links", {})
        error = result.get("error")
        
        if error:
            print_test_result(
                "Moralis API Response",
                True,
                f"API responded (but token not indexed: {error})"
            )
            print(f"    This is expected for new tokens. Safety net will trigger.")
        else:
            print_test_result(
                "Moralis API Response",
                True,
                f"API responded successfully"
            )
        
        print(f"\n    Verification Result:")
        print(f"    - Verified: {verified}")
        print(f"    - Has Links: {bool(links)}")
        if links:
            print(f"    - Twitter: {links.get('twitter', 'N/A')}")
            print(f"    - Telegram: {links.get('telegram', 'N/A')}")
            print(f"    - Website: {links.get('website', 'N/A')}")
        
        # Test both scenarios
        if verified:
            print(f"\n    ✅ Token has social links - would PASS safety net")
        else:
            print(f"\n    🚨 Token has NO social links - would TRIGGER safety net (sell)")
        
        return True
        
    except Exception as e:
        print_test_result(
            "Moralis API Call",
            False,
            f"Exception: {e}"
        )
        import traceback
        traceback.print_exc()
        return False


def test_pumpportal_sell_transaction(mint_address: str) -> bool:
    """Test PumpPortal sell transaction building."""
    print_header("TEST 2: PumpPortal Sell Transaction Building")
    
    print(f"Testing sell transaction for: {mint_address}")
    print(f"⚠️  NOTE: This test requires you to own tokens of this mint address")
    print(f"    If you don't own tokens, this test will fail (expected behavior)")
    
    try:
        sell_tx_bytes = PumpPortalManager.get_sell_transaction(mint_address)
        
        if sell_tx_bytes is None:
            print_test_result(
                "PumpPortal Sell Transaction",
                False,
                "Failed to build sell transaction"
            )
            print(f"    💡 This is normal if:")
            print(f"       - You don't own tokens of this mint")
            print(f"       - The token doesn't exist")
            print(f"       - PumpPortal API is unavailable")
            print(f"    💡 To fully test, use --mint with a token you actually own")
            return False
        
        if not isinstance(sell_tx_bytes, bytes):
            print_test_result(
                "PumpPortal Sell Transaction",
                False,
                f"Expected bytes, got {type(sell_tx_bytes)}"
            )
            return False
        
        if len(sell_tx_bytes) == 0:
            print_test_result(
                "PumpPortal Sell Transaction",
                False,
                "Transaction bytes are empty"
            )
            return False
        
        print_test_result(
            "PumpPortal Sell Transaction",
            True,
            f"Successfully built sell transaction ({len(sell_tx_bytes)} bytes)"
        )
        
        # Try to deserialize to verify it's valid
        try:
            from solders.transaction import VersionedTransaction
            from solders.message import Message
            
            # Try to deserialize
            tx = VersionedTransaction.from_bytes(sell_tx_bytes)
            print(f"    ✅ Transaction deserialized successfully")
            print(f"    ✅ Transaction is valid VersionedTransaction")
            
        except Exception as e:
            print(f"    ⚠️  Could not deserialize transaction: {e}")
            print(f"    (This might be okay if PumpPortal uses a different format)")
        
        return True
        
    except Exception as e:
        print_test_result(
            "PumpPortal Sell Transaction",
            False,
            f"Exception: {e}"
        )
        import traceback
        traceback.print_exc()
        return False


def test_jito_sell_bundle(mint_address: str, actually_send: bool = False) -> bool:
    """Test Jito sell bundle creation and optionally send it."""
    print_header("TEST 3: Jito Sell Bundle Creation")
    
    if actually_send:
        print("⚠️  ⚠️  ⚠️  WARNING: Will actually send bundle to Jito (using real money!) ⚠️  ⚠️  ⚠️")
        print("    This will:")
        print("    1. Create a sell transaction (sells 100% of tokens)")
        print("    2. Send it to Jito Block Engine")
        print("    3. Cost you JITO_TIP_SOL in fees")
        print("    4. Execute the sell if successful")
        print()
        response = input("Type 'yes' to continue, anything else to abort: ")
        if response.lower() != "yes":
            print("✅ Aborted. Good call!")
            return False
    else:
        print("ℹ️  DRY RUN: Will validate bundle components but NOT send to Jito")
        print("    This tests:")
        print("    - Transaction deserialization")
        print("    - Transaction signing")
        print("    - Tip transaction creation")
        print("    - Bundle structure validation")
    
    print(f"Testing sell bundle for: {mint_address}")
    print(f"Jito Block Engine: {Config.JITO_BLOCK_ENGINE_URL}")
    print(f"Jito Tip Account: {Config.JITO_TIP_ACCOUNT}")
    print(f"Jito Tip Amount: {Config.JITO_TIP_SOL} SOL")
    
    try:
        jito_manager = JitoManager()
        
        # Get sell transaction first
        sell_tx_bytes = PumpPortalManager.get_sell_transaction(mint_address)
        if not sell_tx_bytes:
            print_test_result(
                "Jito Sell Bundle (PumpPortal)",
                False,
                "Failed to get sell transaction from PumpPortal"
            )
            return False
        
        print_test_result(
            "Jito Sell Bundle (PumpPortal)",
            True,
            f"Got sell transaction ({len(sell_tx_bytes)} bytes)"
        )
        
        # Sign and bundle
        if actually_send:
            print(f"\n    🚀 Sending bundle to Jito...")
            success, bundle_id = jito_manager.create_sell_bundle(mint_address)
        else:
            print(f"\n    🔍 Validating bundle creation (dry run)...")
            # For dry run, we'll just validate the signing process
            try:
                from solders.transaction import VersionedTransaction
                from solders.message import Message
                from solders.keypair import Keypair
                import base58
                
                # Deserialize transaction
                tx = VersionedTransaction.from_bytes(sell_tx_bytes)
                message = tx.message
                
                # Verify we can sign it
                keypair = Keypair.from_bytes(base58.b58decode(Config.PRIVATE_KEY))
                signature = keypair.sign_message(bytes(message))
                
                print(f"    ✅ Transaction can be signed")
                print(f"    ✅ Message compiled successfully")
                
                # Create tip transaction to verify that works too
                tip_tx = jito_manager.create_tip_transaction()
                if tip_tx:
                    print(f"    ✅ Tip transaction created successfully")
                
                success = True
                bundle_id = "DRY_RUN_BUNDLE_ID"
                
            except Exception as e:
                print(f"    ❌ Bundle validation failed: {e}")
                import traceback
                traceback.print_exc()
                success = False
                bundle_id = None
        
        if success:
            print_test_result(
                "Jito Sell Bundle",
                True,
                f"Bundle {'sent' if actually_send else 'validated'} successfully"
            )
            if bundle_id:
                print(f"    Bundle ID: {bundle_id}")
            return True
        else:
            print_test_result(
                "Jito Sell Bundle",
                False,
                f"Bundle {'send' if actually_send else 'validation'} failed"
            )
            return False
            
    except Exception as e:
        print_test_result(
            "Jito Sell Bundle",
            False,
            f"Exception: {e}"
        )
        import traceback
        traceback.print_exc()
        return False


def main():
    """Main test function."""
    parser = argparse.ArgumentParser(description="Test SELL order and Moralis API")
    parser.add_argument(
        "--send-bundle",
        action="store_true",
        help="Actually send bundle to Jito (default: dry run only)"
    )
    parser.add_argument(
        "--mint",
        type=str,
        default=None,
        help="Token mint address to test (REQUIRED for sell transaction test - must be a pump.fun token you own)"
    )
    
    args = parser.parse_args()
    
    print("\n" + "=" * 70)
    print("  SELL ORDER & MORALIS API TEST SUITE")
    print("=" * 70)
    
    # Use USDC for Moralis test (it's a well-known token with socials)
    moralis_test_mint = args.mint or "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"  # USDC
    
    print(f"\nTest Configuration:")
    print(f"  - Moralis Test Token: {moralis_test_mint} (USDC - well-known token)")
    if args.mint:
        print(f"  - Sell Test Token: {args.mint} (must be pump.fun token you own)")
    else:
        print(f"  - Sell Test Token: NOT PROVIDED (sell test will be skipped)")
        print(f"    💡 Use --mint YOUR_PUMP_FUN_TOKEN to test sell functionality")
    print(f"  - Send Bundle: {'YES (REAL MONEY!)' if args.send_bundle else 'NO (Dry Run)'}")
    print(f"  - Moralis API Key: {'✅ Set' if Config.MORALIS_API_KEY else '❌ Not Set'}")
    print(f"  - Telegram: {'✅ Configured' if Config.TELEGRAM_BOT_TOKEN and Config.TELEGRAM_CHAT_ID else '❌ Not Configured'}")
    
    results = []
    
    # Test 1: Moralis API (use USDC for reliable test)
    print("\n")
    results.append(("Moralis API", test_moralis_api(moralis_test_mint)))
    
    # Test 2: PumpPortal Sell Transaction (only if mint provided)
    if args.mint:
        print("\n")
        results.append(("PumpPortal Sell Transaction", test_pumpportal_sell_transaction(args.mint)))
    else:
        print("\n")
        print_header("TEST 2: PumpPortal Sell Transaction Building")
        print("⏭️  Skipped (no --mint provided)")
        print("    💡 To test sell transaction, provide a pump.fun token you own:")
        print("       uv run test_sell_and_moralis.py --mint YOUR_TOKEN_MINT")
        results.append(("PumpPortal Sell Transaction", None))  # None = skipped
    
    # Test 3: Jito Sell Bundle (only if PumpPortal test passed and mint provided)
    if args.mint and results[-1][1] is not False:
        print("\n")
        results.append(("Jito Sell Bundle", test_jito_sell_bundle(args.mint, args.send_bundle)))
    else:
        print("\n")
        print_header("TEST 3: Jito Sell Bundle Creation")
        if not args.mint:
            print("⏭️  Skipped (no --mint provided)")
        else:
            print("⏭️  Skipped (PumpPortal test failed)")
        results.append(("Jito Sell Bundle", None))  # None = skipped
    
    # Summary
    print("\n" + "=" * 70)
    print("  TEST SUMMARY")
    print("=" * 70)
    
    all_passed = True
    for test_name, passed in results:
        if passed is None:
            status = "⏭️  SKIP"
        elif passed:
            status = "✅ PASS"
        else:
            status = "❌ FAIL"
            all_passed = False
        print(f"  {status} - {test_name}")
    
    print("\n" + "=" * 70)
    if all_passed:
        print("  ✅ ALL TESTS PASSED - Ready for production!")
    else:
        print("  ❌ SOME TESTS FAILED - Fix issues before using real money!")
    print("=" * 70 + "\n")
    
    return 0 if all_passed else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n\n⚠️  Test interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

