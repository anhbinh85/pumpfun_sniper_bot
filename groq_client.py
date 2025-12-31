"""Groq API client for token analysis (website, sentiment, trend, final assessment)."""
import requests
import json
from typing import Optional, Dict, List
from datetime import datetime
from config import Config


class GroqClient:
    """Client for interacting with Groq API for token analysis."""
    
    BASE_URL = "https://api.groq.com/openai/v1/chat/completions"
    
    @staticmethod
    def analyze_website_quality(website_url: str) -> Optional[Dict]:
        """
        Analyze website quality and professionalism using Groq API.
        
        Args:
            website_url: Website URL to analyze
        
        Returns:
            Dictionary with analysis results containing 'analysis' key with parsed JSON,
            or None if API call fails
        """
        if not Config.GROQ_ENABLED:
            return None
        
        if not Config.GROQ_API_KEY:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ⚠️  Groq API key not configured")
            return None
        
        headers = {
            "Authorization": f"Bearer {Config.GROQ_API_KEY}",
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
            "model": Config.GROQ_MODEL,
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
        
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"[{timestamp}] 🤖 Groq: Analyzing website quality...")
        
        try:
            response = requests.post(GroqClient.BASE_URL, headers=headers, json=payload, timeout=30)
            
            if response.status_code != 200:
                timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                print(f"[{timestamp}] ⚠️  Groq API error: {response.status_code}")
                return None
            
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            
            # Try to parse JSON from response
            try:
                json_start = content.find("{")
                json_end = content.rfind("}") + 1
                if json_start >= 0 and json_end > json_start:
                    json_str = content[json_start:json_end]
                    analysis = json.loads(json_str)
                    timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                    print(f"[{timestamp}] ✅ Groq: Website analysis complete (Score: {analysis.get('quality_score', 'N/A')})")
                    return {"success": True, "analysis": analysis, "raw_response": content}
                else:
                    return {"success": True, "raw_response": content}
            except json.JSONDecodeError:
                return {"success": True, "raw_response": content}
        
        except requests.exceptions.Timeout:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ⚠️  Groq API timeout")
            return None
        except Exception as e:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ⚠️  Groq API error: {e}")
            return None
    
    @staticmethod
    def analyze_sentiment(tweets: List[Dict], token_name: str = "Token", market_data: Optional[Dict] = None) -> Optional[Dict]:
        """
        Analyze Twitter sentiment with focus on predictive signals.
        
        Args:
            tweets: List of tweet dictionaries from Twitter API
            token_name: Name of the token for context
            market_data: Optional market data to provide context
        
        Returns:
            Dictionary with sentiment analysis results or None if failed
        """
        if not Config.GROQ_ENABLED:
            return None
        
        if not Config.GROQ_API_KEY:
            return None
        
        if not tweets:
            return None
        
        headers = {
            "Authorization": f"Bearer {Config.GROQ_API_KEY}",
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
    "momentum_indicators": "<GROWING|STABLE|DECLINING>",
    "positive_signals": ["<item1>", "<item2>"],
    "red_flags": ["<item1>", "<item2>"],
    "verdict": "<POSITIVE|NEUTRAL|NEGATIVE>",
    "reasoning": "<brief explanation>"
}}"""
        
        payload = {
            "model": Config.GROQ_MODEL,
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
        
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"[{timestamp}] 🤖 Groq: Analyzing sentiment ({len(tweet_texts)} tweets)...")
        
        try:
            response = requests.post(GroqClient.BASE_URL, headers=headers, json=payload, timeout=30)
            
            if response.status_code != 200:
                timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                print(f"[{timestamp}] ⚠️  Groq API error: {response.status_code}")
                return None
            
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            
            # Parse JSON
            try:
                json_start = content.find("{")
                json_end = content.rfind("}") + 1
                if json_start >= 0 and json_end > json_start:
                    json_str = content[json_start:json_end]
                    analysis = json.loads(json_str)
                    timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                    print(f"[{timestamp}] ✅ Groq: Sentiment analysis complete (Score: {analysis.get('sentiment_score', 'N/A')}, Verdict: {analysis.get('verdict', 'N/A')})")
                    return {"success": True, "analysis": analysis, "raw_response": content}
                else:
                    return {"success": True, "raw_response": content}
            except json.JSONDecodeError:
                return {"success": True, "raw_response": content}
        
        except requests.exceptions.Timeout:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ⚠️  Groq API timeout")
            return None
        except Exception as e:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ⚠️  Groq API error: {e}")
            return None
    
    @staticmethod
    def analyze_trend(tweets: List[Dict], token_name: str = "Token", market_data: Optional[Dict] = None) -> Optional[Dict]:
        """
        Analyze Twitter trend with focus on predictive signals.
        
        Args:
            tweets: List of tweet dictionaries with timestamps and engagement metrics
            token_name: Name of the token for context
            market_data: Optional market data to provide context
        
        Returns:
            Dictionary with trend analysis results or None if failed
        """
        if not Config.GROQ_ENABLED:
            return None
        
        if not Config.GROQ_API_KEY:
            return None
        
        if not tweets:
            return None
        
        headers = {
            "Authorization": f"Bearer {Config.GROQ_API_KEY}",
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
    "early_adoption_signals": "<text>",
    "community_growth_trajectory": "<text>",
    "pump_potential": "<text>",
    "verdict": "<STRONG_TREND|MODERATE_TREND|WEAK_TREND>",
    "reasoning": "<brief explanation>"
}}"""
        
        payload = {
            "model": Config.GROQ_MODEL,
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
        
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"[{timestamp}] 🤖 Groq: Analyzing trend ({len(trend_data)} data points)...")
        
        try:
            response = requests.post(GroqClient.BASE_URL, headers=headers, json=payload, timeout=30)
            
            if response.status_code != 200:
                timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                print(f"[{timestamp}] ⚠️  Groq API error: {response.status_code}")
                return None
            
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            
            # Parse JSON
            try:
                json_start = content.find("{")
                json_end = content.rfind("}") + 1
                if json_start >= 0 and json_end > json_start:
                    json_str = content[json_start:json_end]
                    analysis = json.loads(json_str)
                    timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                    print(f"[{timestamp}] ✅ Groq: Trend analysis complete (Score: {analysis.get('trend_score', 'N/A')}, Verdict: {analysis.get('verdict', 'N/A')})")
                    return {"success": True, "analysis": analysis, "raw_response": content}
                else:
                    return {"success": True, "raw_response": content}
            except json.JSONDecodeError:
                return {"success": True, "raw_response": content}
        
        except requests.exceptions.Timeout:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ⚠️  Groq API timeout")
            return None
        except Exception as e:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ⚠️  Groq API error: {e}")
            return None
    
    @staticmethod
    def final_assessment(
        website_analysis: Optional[Dict],
        sentiment_analysis: Optional[Dict],
        trend_analysis: Optional[Dict],
        twitter_metrics: Dict,
        token_name: str = "Token",
        market_data: Optional[Dict] = None
    ) -> Optional[Dict]:
        """
        Perform final risk assessment synthesizing all analysis data.
        
        Args:
            website_analysis: Website quality analysis results
            sentiment_analysis: Sentiment analysis results
            trend_analysis: Trend analysis results
            twitter_metrics: Twitter engagement metrics
            token_name: Name of the token
            market_data: Optional market data
        
        Returns:
            Dictionary with final assessment containing 'analysis' key with parsed JSON,
            or None if API call fails
        """
        if not Config.GROQ_ENABLED:
            return None
        
        if not Config.GROQ_API_KEY:
            return None
        
        headers = {
            "Authorization": f"Bearer {Config.GROQ_API_KEY}",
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
            "model": Config.GROQ_MODEL,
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
        
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"[{timestamp}] 🤖 Groq: Performing final assessment...")
        
        try:
            response = requests.post(GroqClient.BASE_URL, headers=headers, json=payload, timeout=30)
            
            if response.status_code != 200:
                timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                print(f"[{timestamp}] ⚠️  Groq API error: {response.status_code}")
                return None
            
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            
            # Parse JSON
            try:
                json_start = content.find("{")
                json_end = content.rfind("}") + 1
                if json_start >= 0 and json_end > json_start:
                    json_str = content[json_start:json_end]
                    analysis = json.loads(json_str)
                    timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                    recommendation = analysis.get("recommendation", "UNKNOWN")
                    confidence = analysis.get("confidence_score", 0)
                    print(f"[{timestamp}] ✅ Groq: Final assessment complete")
                    print(f"[{timestamp}]    Recommendation: {recommendation}")
                    print(f"[{timestamp}]    Confidence: {confidence}/100")
                    print(f"[{timestamp}]    Risk Level: {analysis.get('risk_level', 'N/A')}")
                    return {"success": True, "analysis": analysis, "raw_response": content}
                else:
                    return {"success": True, "raw_response": content}
            except json.JSONDecodeError:
                return {"success": True, "raw_response": content}
        
        except requests.exceptions.Timeout:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ⚠️  Groq API timeout")
            return None
        except Exception as e:
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ⚠️  Groq API error: {e}")
            return None

