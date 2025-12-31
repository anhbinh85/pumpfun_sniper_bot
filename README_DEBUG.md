# Debugging the Bot

## Current Status
The bot connects to PumpPortal WebSocket but may not be receiving messages.

## To Test:

1. **Check if WebSocket is receiving ANY messages:**
```bash
cd /home/anhbinh85/github_open_source/sniper_bot
source .venv/bin/activate
python3 test_websocket.py
```

2. **Run bot with debug logging:**
```bash
cd /home/anhbinh85/github_open_source/sniper_bot
uv run main.py
```

The bot now logs:
- Every WebSocket message received
- Message keys and txType
- Full filter process when tokens are detected

## Possible Issues:
1. No new tokens being created (WebSocket works but no events)
2. WebSocket endpoint changed
3. Message format different than expected
4. Need subscription message first

## Next Steps:
- Check PumpPortal API documentation
- Verify WebSocket endpoint is correct
- Test with known working PumpPortal client
