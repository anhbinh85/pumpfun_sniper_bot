"""DexScreener API client for token profile information."""
import requests
from typing import Optional, Dict, List
from datetime import datetime


class DexScreenerClient:
    """Client for interacting with DexScreener API to fetch token profiles."""
    
    BASE_URL = "https://api.dexscreener.com/latest/dex/tokens"
    
    @staticmethod
    def get_token_profile(mint_address: str) -> Optional[Dict]:
        """
        Get token profile from DexScreener API.
        
        Args:
            mint_address: Token mint address to fetch profile for
            
        Returns:
            Dictionary containing:
            - websites: List of website URLs
            - socials: List of social media URLs
            - pairAddress: First pair address (if available)
            Or None if API call fails or no data available
        """
        try:
            url = f"{DexScreenerClient.BASE_URL}/{mint_address}"
            
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] 🔍 Calling DexScreener API for {mint_address[:8]}...")
            
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            # Check if pairs array exists and is not empty
            if not isinstance(data, dict) or "pairs" not in data:
                timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                print(f"[{timestamp}] ⚠️  DexScreener: Response missing 'pairs' field")
                return None
            
            pairs = data.get("pairs", [])
            if not pairs or len(pairs) == 0:
                timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                print(f"[{timestamp}] ⚠️  DexScreener: No pairs found for token")
                return None
            
            # Get first pair
            first_pair = pairs[0]
            pair_address = first_pair.get("pairAddress", "")
            
            # Extract websites and socials from info field (if exists)
            # Note: Some tokens may not have info field, so we handle it gracefully
            websites = []
            socials = []
            
            if "info" in first_pair and isinstance(first_pair.get("info"), dict):
                info = first_pair.get("info", {})
                websites_raw = info.get("websites", [])
                socials_raw = info.get("socials", [])
            else:
                # If info field doesn't exist, token may not have social links on DexScreener
                # This is not an error, just means no links available - return empty lists
                timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                print(f"[{timestamp}] ℹ️  DexScreener: No 'info' field (token may not have social links indexed)")
                websites_raw = []
                socials_raw = []
            
            # Extract URLs from websites (can be list of strings OR list of dicts with 'url' key)
            websites = []
            if isinstance(websites_raw, list):
                for item in websites_raw:
                    if isinstance(item, str):
                        websites.append(item.strip())
                    elif isinstance(item, dict) and "url" in item:
                        url = item.get("url", "")
                        if url and isinstance(url, str):
                            websites.append(url.strip())
            
            # Extract socials with type information (for identifying Twitter)
            # Keep as list of dicts with 'url' and 'type' for scenario 2 to check Twitter specifically
            socials = []
            if isinstance(socials_raw, list):
                for item in socials_raw:
                    if isinstance(item, str):
                        # If it's a string, try to infer type from URL
                        url = item.strip()
                        if url:
                            social_type = "unknown"
                            if "twitter.com" in url.lower() or "x.com" in url.lower():
                                social_type = "twitter"
                            elif "telegram" in url.lower():
                                social_type = "telegram"
                            elif "discord" in url.lower():
                                social_type = "discord"
                            socials.append({"url": url, "type": social_type})
                    elif isinstance(item, dict) and "url" in item:
                        url = item.get("url", "").strip()
                        if url:
                            # Preserve type if available, otherwise infer from URL
                            social_type = item.get("type", "unknown")
                            if social_type == "unknown":
                                if "twitter.com" in url.lower() or "x.com" in url.lower():
                                    social_type = "twitter"
                                elif "telegram" in url.lower():
                                    social_type = "telegram"
                                elif "discord" in url.lower():
                                    social_type = "discord"
                            socials.append({"url": url, "type": social_type})
            
            # Filter out empty values
            websites = [w for w in websites if w]
            socials = [s for s in socials if s.get("url")]
            
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] 📊 DexScreener Profile Retrieved:")
            print(f"[{timestamp}]    Websites: {len(websites)} found")
            print(f"[{timestamp}]    Socials: {len(socials)} found")
            if websites:
                print(f"[{timestamp}]    Website URLs: {websites[:3]}")  # Show first 3
            if socials:
                # Show social URLs (extract from dicts if needed)
                social_urls = [s["url"] if isinstance(s, dict) else s for s in socials[:3]]
                print(f"[{timestamp}]    Social URLs: {social_urls}")
            
            return {
                "websites": websites,
                "socials": socials,
                "pairAddress": pair_address
            }
            
        except requests.exceptions.HTTPError as e:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            if e.response.status_code == 404:
                print(f"[{timestamp}] ⚠️  DexScreener: Token not found (404)")
            else:
                print(f"[{timestamp}] ⚠️  DexScreener API HTTP Error {e.response.status_code}: {e}")
            return None
        except requests.exceptions.RequestException as e:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ⚠️  DexScreener API Error: {e}")
            return None
        except Exception as e:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ⚠️  Error getting DexScreener profile: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    @staticmethod
    def get_token_market_data(mint_address: str) -> Optional[Dict]:
        """
        Get market data from DexScreener API (price, volume, market cap, etc.).
        
        Args:
            mint_address: Token mint address to fetch market data for
        
        Returns:
            Dictionary containing:
            - priceUsd: Current price in USD
            - priceChange24h: 24h price change percentage
            - priceChange1h: 1h price change percentage
            - volume24h: 24h volume in USD
            - marketCap: Market cap in USD
            - liquidity: Liquidity in USD
            - txns24h: Dict with buys and sells counts
            - tokenName: Token name
            - tokenSymbol: Token symbol
            Or None if API call fails or no data available
        """
        try:
            url = f"{DexScreenerClient.BASE_URL}/{mint_address}"
            
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] 🔍 Fetching market data from DexScreener for {mint_address[:8]}...")
            
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            # Check if pairs array exists and is not empty
            if not isinstance(data, dict) or "pairs" not in data:
                timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                print(f"[{timestamp}] ⚠️  DexScreener: Response missing 'pairs' field")
                return None
            
            pairs = data.get("pairs", [])
            if not pairs or len(pairs) == 0:
                timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                print(f"[{timestamp}] ⚠️  DexScreener: No pairs found for token")
                return None
            
            # Get first pair (most liquid)
            pair = pairs[0]
            
            # Extract market data
            price_usd = pair.get("priceUsd")
            if price_usd:
                try:
                    price_usd = float(price_usd)
                except (ValueError, TypeError):
                    price_usd = None
            
            price_change = pair.get("priceChange", {})
            price_change_24h = price_change.get("h24")
            if price_change_24h is not None:
                try:
                    price_change_24h = float(price_change_24h)
                except (ValueError, TypeError):
                    price_change_24h = None
            
            price_change_1h = price_change.get("h1")
            if price_change_1h is not None:
                try:
                    price_change_1h = float(price_change_1h)
                except (ValueError, TypeError):
                    price_change_1h = None
            
            volume = pair.get("volume", {})
            volume_24h = volume.get("h24")
            if volume_24h is not None:
                try:
                    volume_24h = float(volume_24h)
                except (ValueError, TypeError):
                    volume_24h = None
            
            market_cap = pair.get("marketCap")
            if market_cap is not None:
                try:
                    market_cap = float(market_cap)
                except (ValueError, TypeError):
                    market_cap = None
            
            liquidity = pair.get("liquidity", {})
            liquidity_usd = liquidity.get("usd")
            if liquidity_usd is not None:
                try:
                    liquidity_usd = float(liquidity_usd)
                except (ValueError, TypeError):
                    liquidity_usd = None
            
            txns = pair.get("txns", {})
            txns_24h = txns.get("h24", {})
            
            base_token = pair.get("baseToken", {})
            token_name = base_token.get("name", "")
            token_symbol = base_token.get("symbol", "")
            
            market_data = {
                "priceUsd": price_usd,
                "priceChange24h": price_change_24h,
                "priceChange1h": price_change_1h,
                "volume24h": volume_24h,
                "marketCap": market_cap,
                "liquidity": liquidity_usd,
                "txns24h": {
                    "buys": txns_24h.get("buys"),
                    "sells": txns_24h.get("sells")
                },
                "tokenName": token_name,
                "tokenSymbol": token_symbol
            }
            
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] 📊 Market Data Retrieved:")
            if price_change_24h is not None:
                print(f"[{timestamp}]    24h Change: {price_change_24h:.2f}%")
            if volume_24h is not None:
                print(f"[{timestamp}]    24h Volume: ${volume_24h:,.2f}")
            if market_cap is not None:
                print(f"[{timestamp}]    Market Cap: ${market_cap:,.2f}")
            
            return market_data
            
        except requests.exceptions.HTTPError as e:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            if e.response.status_code == 404:
                print(f"[{timestamp}] ⚠️  DexScreener: Token not found (404)")
            else:
                print(f"[{timestamp}] ⚠️  DexScreener API HTTP Error {e.response.status_code}: {e}")
            return None
        except requests.exceptions.RequestException as e:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ⚠️  DexScreener API Error: {e}")
            return None
        except Exception as e:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ⚠️  Error getting market data: {e}")
            import traceback
            traceback.print_exc()
            return None

