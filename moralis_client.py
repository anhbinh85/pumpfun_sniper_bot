"""Moralis API client for token verification."""
import requests
from typing import Optional, Dict
from config import Config
from datetime import datetime


class MoralisClient:
    """Client for interacting with Moralis API to verify tokens."""
    
    BASE_URL = "https://solana-gateway.moralis.io"
    DISCOVERY_BASE_URL = "https://deep-index.moralis.io/api/v2.2/discovery"
    
    @staticmethod
    def verify_token(mint_address: str) -> Optional[Dict]:
        """
        Verify token using Moralis API.
        
        Args:
            mint_address: Token mint address to verify
            
        Returns:
            Token metadata dict if successful, None otherwise
        """
        if not Config.MORALIS_API_KEY:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ⚠️  Moralis API key not configured, skipping verification")
            return None
        
        try:
            # Moralis Solana API endpoint for token metadata
            # Try multiple endpoint formats as Moralis API structure may vary
            endpoints = [
                f"{MoralisClient.BASE_URL}/token/mainnet/{mint_address}/metadata",
                f"{MoralisClient.BASE_URL}/token/{mint_address}/metadata",
            ]
            
            headers = {
                "X-API-Key": Config.MORALIS_API_KEY,
                "Accept": "application/json"
            }
            
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] 🔍 Calling Moralis API for {mint_address[:8]}...")
            
            response = None
            last_error = None
            
            # Try each endpoint format
            for url in endpoints:
                try:
                    response = requests.get(url, headers=headers, timeout=5)
                    response.raise_for_status()
                    break  # Success, exit loop
                except requests.exceptions.RequestException as e:
                    last_error = e
                    continue  # Try next endpoint
            
            if response is None:
                raise last_error if last_error else Exception("All endpoint formats failed")
            
            response.raise_for_status()
            
            data = response.json()
            
            # Moralis response structure may vary
            # Check for links in multiple possible locations
            links = {}
            if isinstance(data, dict):
                # Try direct links field
                links = data.get("links", {})
                # If not found, try nested in metadata
                if not links and "metadata" in data:
                    metadata = data.get("metadata", {})
                    links = metadata.get("links", {})
                # Also check extensions field (common in token metadata)
                if not links and "extensions" in data:
                    extensions = data.get("extensions", {})
                    links = extensions.get("links", {})
            
            # Check if any social links exist
            has_socials = bool(
                (links.get("twitter") if isinstance(links, dict) else None) or 
                (links.get("telegram") if isinstance(links, dict) else None) or 
                (links.get("website") if isinstance(links, dict) else None) or
                (links.get("discord") if isinstance(links, dict) else None)
            )
            
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            if has_socials:
                print(f"[{timestamp}] ✅ VERIFIED: Socials Found")
                if isinstance(links, dict):
                    print(f"[{timestamp}]    Twitter: {links.get('twitter', 'N/A')}")
                    print(f"[{timestamp}]    Telegram: {links.get('telegram', 'N/A')}")
                    print(f"[{timestamp}]    Website: {links.get('website', 'N/A')}")
                    if links.get('discord'):
                        print(f"[{timestamp}]    Discord: {links.get('discord', 'N/A')}")
            else:
                print(f"[{timestamp}] 🚨 SCAM DETECTED: No Socials")
                # Debug: Print response structure for troubleshooting
                print(f"[{timestamp}]    Response keys: {list(data.keys())[:10] if isinstance(data, dict) else 'N/A'}")
            
            return {
                "verified": has_socials,
                "links": links if isinstance(links, dict) else {},
                "metadata": data
            }
            
        except requests.exceptions.HTTPError as e:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            if e.response.status_code == 404:
                # 404 is common for very new tokens that aren't indexed yet
                print(f"[{timestamp}] ⚠️  Moralis: Token not found (404) - may be too new or not indexed")
                print(f"[{timestamp}]    This is normal for brand new tokens. Treating as unverified.")
                # Return unverified status so safety net triggers
                return {
                    "verified": False,
                    "links": {},
                    "metadata": None,
                    "error": "Token not indexed in Moralis yet"
                }
            else:
                print(f"[{timestamp}] ⚠️  Moralis API HTTP Error {e.response.status_code}: {e}")
                return None
        except requests.exceptions.RequestException as e:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ⚠️  Moralis API Error: {e}")
            return None
        except Exception as e:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ⚠️  Error verifying token: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    @staticmethod
    def get_token_stats(mint_address: str) -> Optional[Dict]:
        """
        Get comprehensive token statistics from Moralis API for gem detection.
        
        Args:
            mint_address: Token mint address to analyze
            
        Returns:
            Dictionary containing:
            - security_score (int): Token security score (0-100)
            - experienced_net_buyers_change (dict): Net buyer statistics over time
            - holders_change (dict): Holder count changes over time
            - links (dict): Social links (twitter, telegram, website, discord)
            - metadata (dict): Full API response for reference
            Or None if API call fails
        """
        if not Config.MORALIS_API_KEY:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ⚠️  Moralis API key not configured, skipping stats retrieval")
            return None
        
        try:
            headers = {
                "X-API-Key": Config.MORALIS_API_KEY,
                "Accept": "application/json"
            }
            
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] 🔍 Calling Moralis API for token stats: {mint_address[:8]}...")
            
            # Use Metadata API as primary (no Premium required)
            endpoints = [
                f"{MoralisClient.BASE_URL}/token/mainnet/{mint_address}/metadata",
                f"{MoralisClient.BASE_URL}/token/{mint_address}/metadata",
            ]
            
            response = None
            data = None
            last_error = None
            
            for url in endpoints:
                try:
                    response = requests.get(url, headers=headers, timeout=10)
                    response.raise_for_status()
                    data = response.json()
                    timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                    print(f"[{timestamp}] ✅ Using Moralis Metadata API")
                    break
                except requests.exceptions.RequestException as e:
                    last_error = e
                    continue
            
            # Optional: Try Discovery API if Metadata API failed (Premium endpoint - keep code for future use)
            if data is None:
                try:
                    discovery_url = f"{MoralisClient.DISCOVERY_BASE_URL}/token?chain=solana&token_address={mint_address}"
                    response = requests.get(discovery_url, headers=headers, timeout=10)
                    if response.status_code == 200:
                        data = response.json()
                        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                        print(f"[{timestamp}] ✅ Using Moralis Discovery API (Premium) as fallback")
                    elif response.status_code == 400:
                        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                        print(f"[{timestamp}] ⚠️  Discovery API not available (Premium required)")
                    else:
                        response.raise_for_status()
                except requests.exceptions.RequestException as e:
                    timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                    print(f"[{timestamp}] ⚠️  Discovery API failed: {e}")
            
            if data is None:
                raise last_error if last_error else Exception("All endpoint formats failed")
            
            # Extract security_score (Discovery API) or score (Metadata API fallback)
            security_score = None
            if isinstance(data, dict):
                # Discovery API returns "security_score" at root level
                security_score = data.get("security_score")
                # Metadata API returns "score" at root level (fallback)
                if security_score is None:
                    security_score = data.get("score")
                # Try nested locations (shouldn't be needed, but just in case)
                if security_score is None and "metadata" in data:
                    security_score = data.get("metadata", {}).get("security_score") or data.get("metadata", {}).get("score")
                if security_score is None and "extensions" in data:
                    security_score = data.get("extensions", {}).get("security_score") or data.get("extensions", {}).get("score")
            
            # Default to 0 if not found (conservative approach)
            if security_score is None:
                security_score = 0
            
            # Convert to int if it's a number
            try:
                security_score = int(float(security_score))
            except (ValueError, TypeError):
                security_score = 0
            
            # Extract experienced_net_buyers_change
            experienced_net_buyers_change = {}
            if isinstance(data, dict):
                experienced_net_buyers_change = data.get("experienced_net_buyers_change", {})
                if not experienced_net_buyers_change and "holder_stats" in data:
                    experienced_net_buyers_change = data.get("holder_stats", {}).get("experienced_net_buyers_change", {})
                if not experienced_net_buyers_change and "stats" in data:
                    experienced_net_buyers_change = data.get("stats", {}).get("experienced_net_buyers_change", {})
            
            # Extract holders_change
            holders_change = {}
            if isinstance(data, dict):
                holders_change = data.get("holders_change", {})
                if not holders_change and "holder_stats" in data:
                    holders_change = data.get("holder_stats", {}).get("holders_change", {})
                if not holders_change and "stats" in data:
                    holders_change = data.get("stats", {}).get("holders_change", {})
            
            # Extract links (handle null case)
            links = None
            if isinstance(data, dict):
                links_value = data.get("links")
                # Handle null/None case - convert to empty dict
                if links_value is None:
                    links = {}
                elif isinstance(links_value, dict):
                    links = links_value
                else:
                    links = {}
                
                # Try nested locations if not found at root
                if not links and "metadata" in data:
                    metadata = data.get("metadata", {})
                    metadata_links = metadata.get("links")
                    if metadata_links is None:
                        links = {}
                    elif isinstance(metadata_links, dict):
                        links = metadata_links
                if not links and "extensions" in data:
                    extensions = data.get("extensions", {})
                    ext_links = extensions.get("links")
                    if ext_links is None:
                        links = {}
                    elif isinstance(ext_links, dict):
                        links = ext_links
            else:
                links = {}
            
            # Ensure links is always a dict (never None)
            if links is None:
                links = {}
            
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] 📊 Token Stats Retrieved:")
            print(f"[{timestamp}]    Security Score: {security_score}/100")
            if experienced_net_buyers_change:
                print(f"[{timestamp}]    Experienced Net Buyers Change: {experienced_net_buyers_change}")
            if holders_change:
                print(f"[{timestamp}]    Holders Change: {holders_change}")
            if links and isinstance(links, dict) and len(links) > 0:
                print(f"[{timestamp}]    Links: {list(links.keys())}")
            else:
                print(f"[{timestamp}]    Links: None")
            
            return {
                "security_score": security_score,
                "experienced_net_buyers_change": experienced_net_buyers_change if isinstance(experienced_net_buyers_change, dict) else {},
                "holders_change": holders_change if isinstance(holders_change, dict) else {},
                "links": links if isinstance(links, dict) else {},
                "metadata": data
            }
            
        except requests.exceptions.HTTPError as e:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            if e.response.status_code == 404:
                print(f"[{timestamp}] ⚠️  Moralis: Token not found (404) - may be too new or not indexed")
                # Return None to indicate token is not available for stats
                return None
            else:
                print(f"[{timestamp}] ⚠️  Moralis API HTTP Error {e.response.status_code}: {e}")
                return None
        except requests.exceptions.RequestException as e:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ⚠️  Moralis API Error: {e}")
            return None
        except Exception as e:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ⚠️  Error getting token stats: {e}")
            import traceback
            traceback.print_exc()
            return None

