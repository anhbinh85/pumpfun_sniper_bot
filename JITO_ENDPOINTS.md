# Jito Block Engine Endpoints - Test Results

## Test Results Summary

Based on comprehensive testing, here are the ranked endpoints:

### 🥇 Best: New York (US)
- **URL**: `https://ny.mainnet.block-engine.jito.wtf/api/v1/bundles`
- **Success Rate**: 60.0%
- **Rate Limit Rate**: 40.0%
- **Avg Response Time**: 814.8ms
- **Recommendation**: ✅ **USE THIS ONE**

### 🥈 Second: Amsterdam (Default) (EU)
- **URL**: `https://mainnet.block-engine.jito.wtf/api/v1/bundles`
- **Success Rate**: 40.0%
- **Rate Limit Rate**: 60.0%
- **Avg Response Time**: 691.0ms (fastest)
- **Note**: Faster but more rate limiting

### 🥉 Third: Salt Lake City (US)
- **URL**: `https://slc.mainnet.block-engine.jito.wtf/api/v1/bundles`
- **Success Rate**: 40.0%
- **Rate Limit Rate**: 60.0%
- **Avg Response Time**: 967.9ms

### Other Options:
- **Frankfurt (EU)**: `https://frankfurt.mainnet.block-engine.jito.wtf/api/v1/bundles` - 20% success, 80% rate limits
- **Tokyo (ASIA)**: `https://tokyo.mainnet.block-engine.jito.wtf/api/v1/bundles` - 40% success, 60% rate limits, slower
- **NextBlock**: `https://api.nextblock.io/api/v1/bundle` - ❌ Currently down (connection errors)

## Update Your .env File

```bash
# Recommended (Best Performance)
JITO_BLOCK_ENGINE_URL=https://ny.mainnet.block-engine.jito.wtf/api/v1/bundles

# Alternative (Fastest but more rate limits)
# JITO_BLOCK_ENGINE_URL=https://mainnet.block-engine.jito.wtf/api/v1/bundles
```

## Test Scripts

- `test_jito_endpoints.py` - Quick test (3 attempts per endpoint)
- `test_jito_endpoints_detailed.py` - Detailed test (5 attempts with delays)

Run tests anytime with:
```bash
uv run test_jito_endpoints_detailed.py
```
