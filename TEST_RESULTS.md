# API Test Results

## Test Token
`4PZr9qHPRMMFxEVmGg4iCzonQ14zZd7iqA4YkfkDpump`

## Moralis API

### Discovery API (Premium Endpoint)
- **Endpoint**: `https://deep-index.moralis.io/api/v2.2/discovery/token?chain=solana&token_address={mint}`
- **Status**: Returns 400 for non-Premium accounts
- **Response Structure** (from user's example):
  ```json
  {
    "security_score": 36,
    "links": null,
    "holders_change": {...},
    "experienced_net_buyers_change": {...},
    ...
  }
  ```

### Metadata API (Standard Endpoint)
- **Endpoint**: `https://solana-gateway.moralis.io/token/mainnet/{mint}/metadata`
- **Status**: ✅ Works with standard API key
- **Response Structure**:
  ```json
  {
    "score": 35,
    "links": {
      "twitter": "...",
      "website": "...",
      "moralis": "..."
    },
    ...
  }
  ```

### Implementation
The code now:
1. Tries Discovery API first (Premium endpoint)
2. Falls back to Metadata API if Premium not available
3. Maps `score` → `security_score` when using Metadata API fallback

## DexScreener API

### Endpoint
- **URL**: `https://api.dexscreener.com/latest/dex/tokens/{mint}`
- **Status**: ✅ Works (no API key required)

### Response Structure
```json
{
  "pairs": [
    {
      "pairAddress": "...",
      "baseToken": {...},
      "info": {
        "websites": [...],
        "socials": [...]
      }
    }
  ]
}
```

**Note**: The `info` field may be missing for some tokens. The code handles this gracefully.

## Notes

- Discovery API requires Premium plan access
- Metadata API `score` field is used as fallback for `security_score`
- DexScreener `info` field is optional and may not exist for all tokens

