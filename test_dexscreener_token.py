#!/usr/bin/env python3
"""Test script to simulate bot's DexScreener API logic for a specific token."""

from dexscreener_client import DexScreenerClient

# Test token address
TEST_TOKEN = "AbeDBXvqGnmcvX8NtQg5qgREFTw7HynkCc4u97xcpump"

print("="*80)
print("TESTING DEXSCREENER API LOGIC (Same as Bot)")
print("="*80)
print(f"Token Address: {TEST_TOKEN}")
print()

# Step 1: Call DexScreener API (same as bot does)
print("Step 1: Calling DexScreener API...")
print("-"*80)
dex_profile = DexScreenerClient.get_token_profile(TEST_TOKEN)
print()

if dex_profile is None:
    print("="*80)
    print("❌ RESULT: DexScreener profile unavailable")
    print("   Token may be too new or API unavailable")
    print("="*80)
else:
    print("="*80)
    print("Step 2: Processing DexScreener Response (Same as DexScreenerWorker)")
    print("="*80)
    
    # Extract websites and socials (same logic as DexScreenerWorker)
    websites = dex_profile.get("websites", [])
    socials = dex_profile.get("socials", [])
    
    print(f"Websites found: {len(websites)}")
    print(f"Socials found: {len(socials)}")
    print()
    
    # Step 2: Check for website (at least one required)
    has_website = len(websites) > 0
    
    print("Step 3: Checking for Website Link...")
    print("-"*80)
    print(f"Has Website: {'✅ YES' if has_website else '❌ NO'}")
    if websites:
        print(f"Website URLs: {websites[:3]}")
    print()
    
    # Step 3: Check for Twitter (must have at least one Twitter URL)
    has_twitter = False
    twitter_url = None
    
    print("Step 4: Checking for Twitter Link...")
    print("-"*80)
    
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
    
    print(f"Has Twitter: {'✅ YES' if has_twitter else '❌ NO'}")
    if twitter_url:
        print(f"Twitter URL: {twitter_url}")
    print()
    
    # Step 4: Final Decision (Same as Scenario 2 logic)
    print("="*80)
    print("Step 5: FINAL DECISION (Scenario 2 Logic)")
    print("="*80)
    print(f"Website: {'✅ Found' if has_website else '❌ Missing'}")
    print(f"Twitter: {'✅ Found' if has_twitter else '❌ Missing'}")
    print()
    
    if not has_website:
        print("❌ RESULT: REJECTED")
        print("   Reason: No website URL found (required)")
        print()
        print("📝 Bot Action: Would update status to 'REJECTED' in database")
    elif not has_twitter:
        print("❌ RESULT: REJECTED")
        print("   Reason: No Twitter URL found (required)")
        print()
        print("📝 Bot Action: Would update status to 'REJECTED' in database")
    else:
        print("✅ RESULT: WOULD PASS FILTERS")
        print("   Both website and Twitter found - would execute BUY")
        print()
        print(f"   Website: {websites[0] if websites else 'N/A'}")
        print(f"   Twitter: {twitter_url}")
        print()
        print("📝 Bot Action:")
        print("   1. Send Telegram notification: notify_quality_filters_passed()")
        print("   2. Build buy transaction")
        print("   3. Send bundle via Jito")
        print("   4. Update status to 'PROCESSED'")
    
    print("="*80)

