#!/usr/bin/env python3
"""
Comprehensive test script for Twitter Kaito API and Groq API integration.
Tests both APIs with sample token data to verify functionality.
"""

import requests
import json
import os
import time
from datetime import datetime, timedelta
from typing import Dict, Optional, List
from dotenv import load_dotenv
from dexscreener_client import DexScreenerClient

load_dotenv()

# Twitter Kaito API Configuration
TWITTER_API_KEY = os.getenv("TWITTER_KAITO_API_KEY", "")
TWITTER_BASE_URL = "https://api.twitterapi.io"

# Groq API Configuration
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_ENABLED = os.getenv("GROQ_ENABLED", "true").lower() == "true"
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")  # Updated: llama-3.1-70b-versatile was decommissioned
GROQ_BASE_URL = "https://api.groq.com/openai/v1/chat/completions"

# Test token (a known token for testing - replace with actual token if needed)
TEST_CONTRACT_ADDRESS = "3pTbY9hvYmFqx6KZuzbzgQZrvhT5dYBcAC1SiWe2pump"  # User-specified contract address for testing


def print_section(title: str, char: str = "="):
    """Print a formatted section header."""
    print("\n" + char * 80)
    print(f"  {title}")
    print(char * 80)


def test_twitter_search_by_contract(contract_address: str) -> Optional[Dict]:
    """
    Test Twitter Kaito API search by contract address.
    
    Args:
        contract_address: Solana token contract/mint address
    
    Returns:
        Dictionary with search results and metrics, or None if failed
    """
    print_section("TWITTER KAITO API - SEARCH BY CONTRACT ADDRESS")
    
    url = f"{TWITTER_BASE_URL}/twitter/tweet/advanced_search"
    headers = {
        "x-api-key": TWITTER_API_KEY,
        "Content-Type": "application/json"
    }
    
    # Search for the contract address
    params = {
        "queryType": "Latest",
        "query": contract_address,  # Search by contract address directly
        "pageSize": 50  # Get more results for better metrics
    }
    
    print(f"Contract Address: {contract_address}")
    print(f"Search Query: {contract_address}")
    print(f"URL: {url}")
    print(f"Params: {params}")
    
    try:
        print("\n⏳ Sending request to Twitter Kaito API...")
        response = requests.get(url, headers=headers, params=params, timeout=15)
        print(f"Status Code: {response.status_code}")
        
        if response.status_code != 200:
            print(f"❌ Error: {response.status_code}")
            print(f"Response: {response.text[:500]}")
            return None
        
        data = response.json()
        tweets = data.get("tweets", [])
        print(f"\n✅ Success! Found {len(tweets)} tweets")
        
        if len(tweets) == 0:
            print("⚠️  No tweets found for this contract address")
            return {
                "success": True,
                "total_tweets": 0,
                "metrics": {
                    "total_mentions": 0,
                    "total_engagement": 0,
                    "unique_authors": 0,
                    "verified_mentions": 0,
                    "average_engagement": 0,
                    "engagement_velocity": 0
                },
                "tweets": []
            }
        
        # Filter recent tweets (last 24 hours for testing - can be adjusted)
        cutoff_time = datetime.now() - timedelta(hours=24)
        recent_tweets = []
        
        for tweet in tweets:
            try:
                tweet_time = datetime.strptime(
                    tweet["createdAt"],
                    "%a %b %d %H:%M:%S %z %Y"
                )
                # Convert to naive datetime for comparison
                tweet_time_naive = tweet_time.replace(tzinfo=None)
                cutoff_naive = cutoff_time.replace(tzinfo=None)
                
                if tweet_time_naive >= cutoff_naive:
                    recent_tweets.append(tweet)
            except Exception as e:
                print(f"⚠️  Error parsing tweet time: {e}")
                # Include tweet anyway if time parsing fails (might be older format)
                recent_tweets.append(tweet)
        
        print(f"📊 Recent tweets (last 24 hours): {len(recent_tweets)}")
        
        # If no recent tweets, use all tweets for testing purposes
        if len(recent_tweets) == 0 and len(tweets) > 0:
            print(f"⚠️  No recent tweets found, using all {len(tweets)} tweets for analysis")
            recent_tweets = tweets
        
        # Calculate metrics
        metrics = calculate_twitter_metrics(recent_tweets)
        
        # Display results
        print(f"\n📈 Twitter Metrics:")
        print(f"  Total Mentions (unique tweets): {metrics['total_mentions']}")
        print(f"  Total Engagement (likes + retweets + replies): {metrics['total_engagement']}")
        print(f"  Unique Authors: {metrics['unique_authors']}")
        print(f"  Verified Account Mentions: {metrics['verified_mentions']}")
        print(f"  Average Engagement per Tweet: {metrics['average_engagement']:.2f}")
        print(f"  Engagement Velocity (mentions/hour): {metrics['engagement_velocity']:.2f}")
        
        # Show sample tweets
        print(f"\n📝 Sample Tweets (first 3):")
        for i, tweet in enumerate(recent_tweets[:3], 1):
            print(f"\n  Tweet {i}:")
            print(f"    Author: @{tweet.get('author', {}).get('userName', 'Unknown')}")
            print(f"    Text: {tweet.get('text', '')[:100]}...")
            print(f"    Likes: {tweet.get('likeCount', 0)}, Retweets: {tweet.get('retweetCount', 0)}")
            print(f"    Time: {tweet.get('createdAt', 'Unknown')}")
        
        return {
            "success": True,
            "total_tweets": len(tweets),
            "recent_tweets_count": len(recent_tweets),
            "metrics": metrics,
            "tweets": recent_tweets[:10]  # Store first 10 for Groq analysis
        }
    
    except requests.exceptions.Timeout:
        print("⏱️  Request timeout")
        return None
    except Exception as e:
        print(f"❌ Exception: {e}")
        import traceback
        traceback.print_exc()
        return None


def calculate_twitter_metrics(tweets: List[Dict]) -> Dict:
    """Calculate engagement metrics from tweets."""
    if not tweets:
        return {
            "total_mentions": 0,
            "total_engagement": 0,
            "unique_authors": 0,
            "verified_mentions": 0,
            "average_engagement": 0,
            "engagement_velocity": 0
        }
    
    total_likes = sum(t.get("likeCount", 0) for t in tweets)
    total_retweets = sum(t.get("retweetCount", 0) for t in tweets)
    total_replies = sum(t.get("replyCount", 0) for t in tweets)
    total_engagement = total_likes + total_retweets + total_replies
    
    unique_authors = len(set(t.get("author", {}).get("userName", "") for t in tweets))
    verified_mentions = sum(1 for t in tweets if t.get("author", {}).get("isVerified", False))
    
    average_engagement = total_engagement / len(tweets) if tweets else 0
    
    # Calculate engagement velocity (mentions per hour)
    # Assume all tweets are within the last 24 hours for calculation
    hours_window = 24
    engagement_velocity = len(tweets) / hours_window if hours_window > 0 else 0
    
    return {
        "total_mentions": len(tweets),
        "total_engagement": total_engagement,
        "unique_authors": unique_authors,
        "verified_mentions": verified_mentions,
        "average_engagement": average_engagement,
        "engagement_velocity": engagement_velocity
    }


def test_groq_website_analysis(website_url: str) -> Optional[Dict]:
    """
    Test Groq API for website quality analysis.
    
    Args:
        website_url: Website URL to analyze
    
    Returns:
        Dictionary with analysis results, or None if failed
    """
    print_section("GROQ API - WEBSITE QUALITY ANALYSIS")
    
    if not GROQ_ENABLED:
        print("⚠️  Groq is disabled (GROQ_ENABLED=false)")
        return None
    
    if not GROQ_API_KEY or GROQ_API_KEY == "your_key":
        print("❌ Error: GROQ_API_KEY not set in .env")
        return None
    
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }
    
    prompt = f"""Analyze the following website URL for quality and professionalism:

Website URL: {website_url}

Please provide:
1. Quality Score (0-100): A numerical score indicating overall website quality
2. Professionalism Assessment: Brief assessment of design, content, and legitimacy
3. Key Strengths: List 2-3 positive aspects
4. Key Concerns: List 2-3 potential red flags or concerns
5. Overall Verdict: "HIGH_QUALITY", "MODERATE_QUALITY", or "LOW_QUALITY"

IMPORTANT: Format your response as JSON with the following structure:
{{
    "quality_score": <number>,
    "professionalism": "<text>",
    "strengths": ["<item1>", "<item2>"],
    "concerns": ["<item1>", "<item2>"],
    "verdict": "<HIGH_QUALITY|MODERATE_QUALITY|LOW_QUALITY>",
    "reasoning": "<brief explanation>"
}}

If you cannot access the website, indicate that in the response."""
    
    payload = {
        "model": GROQ_MODEL,
        "messages": [
            {
                "role": "system",
                "content": "You are an expert web analyst specializing in evaluating website quality, professionalism, and legitimacy for cryptocurrency projects."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        "temperature": 0.3,
        "max_tokens": 1000
    }
    
    print(f"Website URL: {website_url}")
    print(f"Model: {GROQ_MODEL}")
    
    try:
        print("\n⏳ Sending request to Groq API...")
        response = requests.post(GROQ_BASE_URL, headers=headers, json=payload, timeout=30)
        print(f"Status Code: {response.status_code}")
        
        if response.status_code != 200:
            print(f"❌ Error: {response.status_code}")
            print(f"Response: {response.text[:500]}")
            return None
        
        data = response.json()
        content = data["choices"][0]["message"]["content"]
        
        print(f"\n✅ Success! Received response from Groq")
        print(f"\n📄 Raw Response:")
        print("-" * 80)
        print(content)
        print("-" * 80)
        
        # Try to parse JSON from response
        try:
            # Extract JSON from response (might be wrapped in markdown code blocks)
            json_start = content.find("{")
            json_end = content.rfind("}") + 1
            if json_start >= 0 and json_end > json_start:
                json_str = content[json_start:json_end]
                analysis = json.loads(json_str)
                print(f"\n✅ Parsed JSON successfully")
                return {"success": True, "analysis": analysis, "raw_response": content}
            else:
                print(f"\n⚠️  Could not extract JSON from response")
                return {"success": True, "raw_response": content}
        except json.JSONDecodeError as e:
            print(f"\n⚠️  JSON parse error: {e}")
            return {"success": True, "raw_response": content}
    
    except requests.exceptions.Timeout:
        print("⏱️  Request timeout")
        return None
    except Exception as e:
        print(f"❌ Exception: {e}")
        import traceback
        traceback.print_exc()
        return None


def test_groq_sentiment_analysis(tweets: List[Dict], token_name: str = "Token", market_data: Optional[Dict] = None) -> Optional[Dict]:
    """
    Test Groq API for Twitter sentiment analysis with focus on predictive signals.
    
    Args:
        tweets: List of tweet dictionaries from Twitter API
        token_name: Name of the token for context
        market_data: Optional market data to provide context
    
    Returns:
        Dictionary with sentiment analysis results, or None if failed
    """
    print_section("GROQ API - TWITTER SENTIMENT ANALYSIS")
    
    if not GROQ_ENABLED:
        print("⚠️  Groq is disabled (GROQ_ENABLED=false)")
        return None
    
    if not GROQ_API_KEY or GROQ_API_KEY == "your_key":
        print("❌ Error: GROQ_API_KEY not set in .env")
        return None
    
    if not tweets:
        print("⚠️  No tweets provided for sentiment analysis")
        return None
    
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }
    
    # Prepare tweet data for analysis
    tweet_texts = []
    for tweet in tweets[:20]:  # Limit to 20 tweets
        tweet_info = {
            "text": tweet.get("text", ""),
            "author": tweet.get("author", {}).get("userName", "Unknown"),
            "likes": tweet.get("likeCount", 0),
            "retweets": tweet.get("retweetCount", 0),
            "verified": tweet.get("author", {}).get("isVerified", False)
        }
        tweet_texts.append(tweet_info)
    
    early_stage_context = ""
    if market_data and market_data.get("priceChange24h"):
        price_change = market_data.get("priceChange24h", 0)
        if price_change < 500:
            early_stage_context = "\n\n⚠️ EARLY STAGE TOKEN: Current price change is under 500% - this is an EARLY OPPORTUNITY. Focus on PREDICTIVE signals that indicate it will pump soon, not current performance."
    
    prompt = f"""PREDICTIVE ANALYSIS: Analyze if these tweets indicate GROWING MOMENTUM that could lead to a pump:

Token: {token_name}
Number of Tweets: {len(tweet_texts)}
{early_stage_context}

Tweets Data:
{json.dumps(tweet_texts, indent=2)}

FOCUS ON PREDICTIVE SIGNALS:
- Is engagement GROWING or declining? (velocity matters)
- Are there REAL users or just bots? (quality over quantity)
- Is sentiment IMPROVING or worsening? (trend direction)
- Is the community BUILDING or stagnant? (growth potential)
- Are there EARLY ADOPTION signals? (virality potential)

Please provide:
1. Sentiment Score (0-100): Overall sentiment (higher = more positive)
2. Sentiment Breakdown: Percentage of positive, neutral, negative
3. Quality Assessment: Brief assessment of tweet quality and authenticity
4. Momentum Indicators: Is engagement GROWING, STABLE, or DECLINING?
5. Key Positive Signals: List 2-3 EARLY indicators that suggest pump potential
6. Key Red Flags: List 2-3 concerns that might prevent pumping
7. Overall Verdict: "POSITIVE" (growing momentum), "NEUTRAL" (stable), or "NEGATIVE" (declining/bots)

IMPORTANT: Format your response as JSON with the following structure:
{{
    "sentiment_score": <number>,
    "sentiment_breakdown": {{
        "positive": <percentage>,
        "neutral": <percentage>,
        "negative": <percentage>
    }},
    "quality_assessment": "<text>",
    "positive_signals": ["<item1>", "<item2>"],
    "red_flags": ["<item1>", "<item2>"],
    "verdict": "<POSITIVE|NEUTRAL|NEGATIVE>",
    "reasoning": "<brief explanation>"
}}"""
    
    payload = {
        "model": GROQ_MODEL,
        "messages": [
            {
                "role": "system",
                "content": "You are an expert cryptocurrency analyst specializing in EARLY DETECTION of social momentum. You excel at identifying GROWING engagement, REAL communities vs bots, and SENTIMENT TRENDS that predict future price movements. You focus on predictive signals (velocity, growth trajectory) rather than absolute numbers."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        "temperature": 0.3,
        "max_tokens": 1500
    }
    
    print(f"Token: {token_name}")
    print(f"Number of Tweets: {len(tweet_texts)}")
    print(f"Model: {GROQ_MODEL}")
    
    try:
        print("\n⏳ Sending request to Groq API...")
        response = requests.post(GROQ_BASE_URL, headers=headers, json=payload, timeout=30)
        print(f"Status Code: {response.status_code}")
        
        if response.status_code != 200:
            print(f"❌ Error: {response.status_code}")
            print(f"Response: {response.text[:500]}")
            return None
        
        data = response.json()
        content = data["choices"][0]["message"]["content"]
        
        print(f"\n✅ Success! Received response from Groq")
        print(f"\n📄 Raw Response:")
        print("-" * 80)
        print(content)
        print("-" * 80)
        
        # Try to parse JSON from response
        try:
            json_start = content.find("{")
            json_end = content.rfind("}") + 1
            if json_start >= 0 and json_end > json_start:
                json_str = content[json_start:json_end]
                analysis = json.loads(json_str)
                print(f"\n✅ Parsed JSON successfully")
                return {"success": True, "analysis": analysis, "raw_response": content}
            else:
                print(f"\n⚠️  Could not extract JSON from response")
                return {"success": True, "raw_response": content}
        except json.JSONDecodeError as e:
            print(f"\n⚠️  JSON parse error: {e}")
            return {"success": True, "raw_response": content}
    
    except requests.exceptions.Timeout:
        print("⏱️  Request timeout")
        return None
    except Exception as e:
        print(f"❌ Exception: {e}")
        import traceback
        traceback.print_exc()
        return None


def test_groq_trend_analysis(tweets: List[Dict], token_name: str = "Token", market_data: Optional[Dict] = None) -> Optional[Dict]:
    """
    Test Groq API for Twitter trend analysis.
    
    Args:
        tweets: List of tweet dictionaries with timestamps and engagement metrics
        token_name: Name of the token for context
    
    Returns:
        Dictionary with trend analysis results, or None if failed
    """
    print_section("GROQ API - TWITTER TREND ANALYSIS")
    
    if not GROQ_ENABLED:
        print("⚠️  Groq is disabled (GROQ_ENABLED=false)")
        return None
    
    if not GROQ_API_KEY or GROQ_API_KEY == "your_key":
        print("❌ Error: GROQ_API_KEY not set in .env")
        return None
    
    if not tweets:
        print("⚠️  No tweets provided for trend analysis")
        return None
    
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }
    
    # Prepare trend data
    trend_data = []
    for tweet in tweets[:30]:  # Limit to 30 tweets
        trend_info = {
            "createdAt": tweet.get("createdAt", ""),
            "likes": tweet.get("likeCount", 0),
            "retweets": tweet.get("retweetCount", 0),
            "replies": tweet.get("replyCount", 0),
            "views": tweet.get("viewCount", 0),
            "author_followers": tweet.get("author", {}).get("followers", 0),
            "verified": tweet.get("author", {}).get("isVerified", False)
        }
        trend_data.append(trend_info)
    
    early_stage_context = ""
    if market_data and market_data.get("priceChange24h"):
        price_change = market_data.get("priceChange24h", 0)
        if price_change < 500:
            early_stage_context = "\n\n⚠️ EARLY STAGE TOKEN: Current price change is under 500% - analyze EARLY SIGNALS that predict future pump, not current performance."
    
    prompt = f"""PREDICTIVE ANALYSIS: Analyze if this trend data indicates PUMP POTENTIAL (early signals):

Token: {token_name}
Number of Data Points: {len(trend_data)}
{early_stage_context}

Trend Data (chronological order):
{json.dumps(trend_data, indent=2)}

FOCUS ON PREDICTIVE TREND INDICATORS:
- Is engagement VELOCITY increasing? (early pump signal)
- Is the community GROWING organically? (viral potential)
- Are unique authors INCREASING? (adoption expanding)
- Is the trend ACCELERATING or decelerating? (momentum building)

Please provide:
1. Trend Score (0-100): PREDICTIVE trend strength - how likely to pump soon (higher = more likely)
2. Trend Direction: "GROWING" (accelerating - BUY signal), "STABLE", or "DECLINING"
3. Engagement Velocity: Is engagement GROWING, STABLE, or DECLINING over time?
4. Early Adoption Signals: Assessment of early user growth and viral potential
5. Community Growth Trajectory: Is the community EXPANDING or stagnating?
6. Pump Potential: Assessment of likelihood to pump based on early signals
7. Overall Verdict: "STRONG_TREND" (high pump potential), "MODERATE_TREND", or "WEAK_TREND" (unlikely to pump)

IMPORTANT: Format your response as JSON with the following structure:
{{
    "trend_score": <number>,
    "trend_direction": "<GROWING|STABLE|DECLINING>",
    "engagement_velocity": "<text>",
    "influencer_involvement": "<text>",
    "community_growth": "<text>",
    "verdict": "<STRONG_TREND|MODERATE_TREND|WEAK_TREND>",
    "reasoning": "<brief explanation>"
}}"""
    
    payload = {
        "model": GROQ_MODEL,
        "messages": [
            {
                "role": "system",
                "content": "You are an expert data analyst specializing in PREDICTIVE trend analysis for cryptocurrency markets. You excel at identifying EARLY TREND SIGNALS that predict future price movements. You focus on velocity, acceleration, and growth trajectories rather than absolute values."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        "temperature": 0.3,
        "max_tokens": 1500
    }
    
    print(f"Token: {token_name}")
    print(f"Number of Data Points: {len(trend_data)}")
    print(f"Model: {GROQ_MODEL}")
    
    try:
        print("\n⏳ Sending request to Groq API...")
        response = requests.post(GROQ_BASE_URL, headers=headers, json=payload, timeout=30)
        print(f"Status Code: {response.status_code}")
        
        if response.status_code != 200:
            print(f"❌ Error: {response.status_code}")
            print(f"Response: {response.text[:500]}")
            return None
        
        data = response.json()
        content = data["choices"][0]["message"]["content"]
        
        print(f"\n✅ Success! Received response from Groq")
        print(f"\n📄 Raw Response:")
        print("-" * 80)
        print(content)
        print("-" * 80)
        
        # Try to parse JSON from response
        try:
            json_start = content.find("{")
            json_end = content.rfind("}") + 1
            if json_start >= 0 and json_end > json_start:
                json_str = content[json_start:json_end]
                analysis = json.loads(json_str)
                print(f"\n✅ Parsed JSON successfully")
                return {"success": True, "analysis": analysis, "raw_response": content}
            else:
                print(f"\n⚠️  Could not extract JSON from response")
                return {"success": True, "raw_response": content}
        except json.JSONDecodeError as e:
            print(f"\n⚠️  JSON parse error: {e}")
            return {"success": True, "raw_response": content}
    
    except requests.exceptions.Timeout:
        print("⏱️  Request timeout")
        return None
    except Exception as e:
        print(f"❌ Exception: {e}")
        import traceback
        traceback.print_exc()
        return None


def test_groq_final_assessment(
    website_analysis: Optional[Dict],
    sentiment_analysis: Optional[Dict],
    trend_analysis: Optional[Dict],
    twitter_metrics: Dict,
    token_name: str = "Token",
    market_data: Optional[Dict] = None
) -> Optional[Dict]:
    """
    Test Groq API for final risk assessment synthesizing all data.
    
    Args:
        website_analysis: Website quality analysis results
        sentiment_analysis: Sentiment analysis results
        trend_analysis: Trend analysis results
        twitter_metrics: Twitter engagement metrics
        token_name: Name of the token
    
    Returns:
        Dictionary with final assessment, or None if failed
    """
    print_section("GROQ API - FINAL RISK ASSESSMENT")
    
    if not GROQ_ENABLED:
        print("⚠️  Groq is disabled (GROQ_ENABLED=false)")
        return None
    
    if not GROQ_API_KEY or GROQ_API_KEY == "your_key":
        print("❌ Error: GROQ_API_KEY not set in .env")
        return None
    
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }
    
    # Prepare synthesis data
    synthesis_data = {
        "token": token_name,
        "twitter_metrics": twitter_metrics,
        "website_analysis": website_analysis.get("analysis") if website_analysis else None,
        "sentiment_analysis": sentiment_analysis.get("analysis") if sentiment_analysis else None,
        "trend_analysis": trend_analysis.get("analysis") if trend_analysis else None,
        "market_data": market_data
    }
    
    # Add market data context to prompt
    market_context = ""
    if market_data:
        price_change_24h = market_data.get("priceChange24h")
        volume_24h = market_data.get("volume24h")
        market_cap = market_data.get("marketCap")
        
        pump_indicator = "🚀 EXTREME PUMP - STRONG BUY SIGNAL!" if price_change_24h and price_change_24h > 1000 else ""
        volume_str = f"${volume_24h:,.2f}" if volume_24h else "N/A"
        mcap_str = f"${market_cap:,.2f}" if market_cap else "N/A"
        buys = market_data.get("txns24h", {}).get("buys", "N/A")
        sells = market_data.get("txns24h", {}).get("sells", "N/A")
        
        market_context = f"""

CURRENT MARKET DATA (for context - token may be early stage):
- Current Price: ${market_data.get("priceUsd")}
- 24h Price Change: {price_change_24h}%
- 24h Volume: {volume_str}
- Market Cap: {mcap_str}
- 1h Price Change: {market_data.get("priceChange1h")}%
- 24h Transactions: {buys} buys, {sells} sells

IMPORTANT: Focus on EARLY PREDICTIVE SIGNALS, not current price performance!
- We want to identify tokens BEFORE they pump, not after
- Small early price movements (under 500%) are acceptable for early entry
- High volume relative to market cap indicates growing interest
- More buys than sells = bullish momentum building
- Focus on whether the token has POTENTIAL to pump based on early indicators

"""
    
    prompt = f"""PREDICTIVE ANALYSIS: Identify if this token has POTENTIAL to pump BEFORE it happens.

Token: {token_name}
{market_context}
All Available Data:
{json.dumps(synthesis_data, indent=2)}

YOUR MISSION: Predict if this token will pump based on EARLY SIGNALS, not current price.

FOCUS ON THESE PREDICTIVE INDICATORS (in order of importance):
1. SOCIAL MOMENTUM: Growing Twitter engagement, increasing mentions/hour, positive sentiment trend
2. COMMUNITY QUALITY: Real users vs bots, verified accounts engaging, organic discussions
3. PROJECT LEGITIMACY: Professional website, real social links, clear project identity
4. EARLY ADOPTION: Growing unique authors, increasing engagement velocity, viral potential
5. MARKET DYNAMICS: Early stage volume building, more buys than sells, liquidity presence

AVOID REACTING TO:
- Tokens that already pumped 1000%+ (too late to buy)
- Current price performance (focus on potential, not past performance)

BUY SIGNALS (Early Stage):
- Growing engagement velocity on Twitter
- Positive sentiment trend with real community
- Quality website/social presence (shows seriousness)
- Early volume building with bullish transaction ratio
- Unique authors increasing (organic growth)
- Professional project presentation

REJECT SIGNALS:
- Bot-dominated Twitter activity
- Declining engagement velocity
- Poor/no website or social presence
- Negative sentiment with no recovery
- Stagnant or declining community growth
- Clear scam indicators

Please provide:
1. Overall Confidence Score (0-100): Confidence in the PREDICTION
2. Risk Level: "LOW", "MODERATE", or "HIGH"
3. Key Strengths: List 2-3 EARLY POSITIVE SIGNALS that predict pump potential
4. Key Risks: List 2-3 concerns that might prevent pumping
5. Recommendation: "BUY" (if early signals suggest pump potential) or "REJECT" (if signals are weak)
6. Reasoning: Detailed explanation focusing on PREDICTIVE SIGNALS, not current price

IMPORTANT: Format your response as JSON with the following structure:
{{
    "confidence_score": <number>,
    "risk_level": "<LOW|MODERATE|HIGH>",
    "key_strengths": ["<item1>", "<item2>"],
    "key_risks": ["<item1>", "<item2>"],
    "recommendation": "<BUY|REJECT>",
    "reasoning": "<detailed explanation>"
}}"""
    
    payload = {
        "model": GROQ_MODEL,
        "messages": [
            {
                "role": "system",
                "content": "You are an expert cryptocurrency trader specializing in EARLY DETECTION of meme coin pumps. Your goal is to identify tokens with PUMP POTENTIAL BEFORE they pump, not after. You excel at recognizing early signals: growing social momentum, quality community building, professional project presentation, and early adoption indicators. You understand that the best entry is when a token shows promise but hasn't pumped yet. You prioritize predictive signals (engagement velocity, sentiment trends, community growth) over current price performance."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        "temperature": 0.2,  # Lower temperature for more deterministic final decisions
        "max_tokens": 2000
    }
    
    print(f"Token: {token_name}")
    print(f"Model: {GROQ_MODEL}")
    
    try:
        print("\n⏳ Sending request to Groq API...")
        response = requests.post(GROQ_BASE_URL, headers=headers, json=payload, timeout=30)
        print(f"Status Code: {response.status_code}")
        
        if response.status_code != 200:
            print(f"❌ Error: {response.status_code}")
            print(f"Response: {response.text[:500]}")
            return None
        
        data = response.json()
        content = data["choices"][0]["message"]["content"]
        
        print(f"\n✅ Success! Received response from Groq")
        print(f"\n📄 Raw Response:")
        print("-" * 80)
        print(content)
        print("-" * 80)
        
        # Try to parse JSON from response
        try:
            json_start = content.find("{")
            json_end = content.rfind("}") + 1
            if json_start >= 0 and json_end > json_start:
                json_str = content[json_start:json_end]
                analysis = json.loads(json_str)
                print(f"\n✅ Parsed JSON successfully")
                return {"success": True, "analysis": analysis, "raw_response": content}
            else:
                print(f"\n⚠️  Could not extract JSON from response")
                return {"success": True, "raw_response": content}
        except json.JSONDecodeError as e:
            print(f"\n⚠️  JSON parse error: {e}")
            return {"success": True, "raw_response": content}
    
    except requests.exceptions.Timeout:
        print("⏱️  Request timeout")
        return None
    except Exception as e:
        print(f"❌ Exception: {e}")
        import traceback
        traceback.print_exc()
        return None


def main():
    """Main test execution."""
    print("=" * 80)
    print("  TWITTER KAITO API + GROQ API INTEGRATION TEST")
    print("=" * 80)
    print(f"\nTimestamp: {datetime.now().isoformat()}")
    
    # Check configuration
    print(f"\n📋 Configuration:")
    print(f"  Twitter API Key: {'✅ Present' if TWITTER_API_KEY else '❌ Missing'}")
    print(f"  Groq API Key: {'✅ Present' if GROQ_API_KEY and GROQ_API_KEY != 'your_key' else '❌ Missing'}")
    print(f"  Groq Enabled: {GROQ_ENABLED}")
    print(f"  Groq Model: {GROQ_MODEL}")
    
    if not TWITTER_API_KEY:
        print("\n❌ ERROR: TWITTER_KAITO_API_KEY not found in .env")
        return
    
    # Test 1: Twitter Search by Contract Address
    print_section("TEST 1: TWITTER SEARCH BY CONTRACT ADDRESS", "=")
    twitter_results = test_twitter_search_by_contract(TEST_CONTRACT_ADDRESS)
    
    if not twitter_results or not twitter_results.get("success"):
        print("\n❌ Twitter API test failed. Cannot proceed with Groq tests that depend on tweet data.")
        return
    
    twitter_metrics = twitter_results.get("metrics", {})
    tweets = twitter_results.get("tweets", [])
    
    # Test 2: Groq Website Analysis - Fetch real website URL and market data from DexScreener
    print_section("TEST 2: GROQ WEBSITE ANALYSIS", "=")
    dex_profile = DexScreenerClient.get_token_profile(TEST_CONTRACT_ADDRESS)
    test_website_url = None
    market_data = None
    
    # Also fetch market data from DexScreener
    try:
        import requests
        url = f"https://api.dexscreener.com/latest/dex/tokens/{TEST_CONTRACT_ADDRESS}"
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            if data.get("pairs") and len(data["pairs"]) > 0:
                pair = data["pairs"][0]
                market_data = {
                    "priceUsd": pair.get("priceUsd"),
                    "priceChange24h": pair.get("priceChange", {}).get("h24"),
                    "priceChange1h": pair.get("priceChange", {}).get("h1"),
                    "volume24h": pair.get("volume", {}).get("h24"),
                    "marketCap": pair.get("marketCap"),
                    "liquidity": pair.get("liquidity", {}).get("usd"),
                    "txns24h": {
                        "buys": pair.get("txns", {}).get("h24", {}).get("buys"),
                        "sells": pair.get("txns", {}).get("h24", {}).get("sells")
                    },
                    "tokenName": pair.get("baseToken", {}).get("name"),
                    "tokenSymbol": pair.get("baseToken", {}).get("symbol")
                }
                print(f"📊 Market Data Retrieved:")
                print(f"   Price 24h Change: {market_data['priceChange24h']}%")
                print(f"   Volume 24h: ${market_data['volume24h']:,.2f}" if market_data.get('volume24h') else "   Volume 24h: N/A")
                print(f"   Market Cap: ${market_data['marketCap']:,.2f}" if market_data.get('marketCap') else "   Market Cap: N/A")
    except Exception as e:
        print(f"⚠️  Could not fetch market data: {e}")
    
    if dex_profile and dex_profile.get("websites"):
        test_website_url = dex_profile["websites"][0]  # Use first website URL
        print(f"✅ Using real website URL from DexScreener: {test_website_url}")
    else:
        print("⚠️  No website URL found in DexScreener, skipping website analysis")
        test_website_url = None
    
    website_analysis = None
    if test_website_url:
        website_analysis = test_groq_website_analysis(test_website_url)
    else:
        print("⚠️  Skipping Groq website analysis - no website URL available")
    
    # Test 3: Groq Sentiment Analysis
    print_section("TEST 3: GROQ SENTIMENT ANALYSIS", "=")
    token_name = "Test Token"
    # Try to get token name from DexScreener if available
    if dex_profile:
        # Extract token name from websites or use contract address short form
        if test_website_url:
            # Try to extract name from website URL (e.g., dogwifcoin.org -> dogwifcoin)
            try:
                domain = test_website_url.replace("https://", "").replace("http://", "").split("/")[0]
                token_name = domain.split(".")[0].replace("-", " ").title()
            except:
                pass
    
    sentiment_analysis = None
    if tweets:
        sentiment_analysis = test_groq_sentiment_analysis(tweets, token_name, market_data)
    else:
        print("⚠️  Skipping sentiment analysis - no tweets available")
    
    # Test 4: Groq Trend Analysis
    print_section("TEST 4: GROQ TREND ANALYSIS", "=")
    trend_analysis = None
    if tweets:
        trend_analysis = test_groq_trend_analysis(tweets, token_name, market_data)
    else:
        print("⚠️  Skipping trend analysis - no tweets available")
    
    # Test 5: Groq Final Assessment
    print_section("TEST 5: GROQ FINAL ASSESSMENT", "=")
    final_assessment = test_groq_final_assessment(
        website_analysis,
        sentiment_analysis,
        trend_analysis,
        twitter_metrics,
        token_name,
        market_data
    )
    
    # Summary
    print_section("TEST SUMMARY", "=")
    print("\n✅ Completed Tests:")
    print(f"  1. Twitter Search by Contract: {'✅ Success' if twitter_results else '❌ Failed'}")
    print(f"  2. Groq Website Analysis: {'✅ Success' if website_analysis else '❌ Failed/Skipped'}")
    print(f"  3. Groq Sentiment Analysis: {'✅ Success' if sentiment_analysis else '❌ Failed/Skipped'}")
    print(f"  4. Groq Trend Analysis: {'✅ Success' if trend_analysis else '❌ Failed/Skipped'}")
    print(f"  5. Groq Final Assessment: {'✅ Success' if final_assessment else '❌ Failed/Skipped'}")
    
    if final_assessment and final_assessment.get("analysis"):
        analysis = final_assessment["analysis"]
        print(f"\n🎯 Final Recommendation: {analysis.get('recommendation', 'N/A')}")
        print(f"   Confidence Score: {analysis.get('confidence_score', 'N/A')}")
        print(f"   Risk Level: {analysis.get('risk_level', 'N/A')}")
    
    print("\n" + "=" * 80)
    print("  TEST COMPLETE")
    print("=" * 80)


if __name__ == "__main__":
    main()

