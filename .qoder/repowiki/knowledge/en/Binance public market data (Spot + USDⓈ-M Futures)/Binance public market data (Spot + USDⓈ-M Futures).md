---
kind: external_dependency
name: Binance public market data (Spot + USDⓈ-M Futures)
slug: binance
category: external_dependency
category_hints:
    - vendor_identity
    - client_constraint
scope:
    - '**'
source_files:
    - exchange/base_client.py
    - exchange/spot_client.py
    - exchange/futures_client.py
    - exchange/websocket_manager.py
    - exchange/market_discovery.py
    - exchange/rate_limiter.py
---

### Binance
- Role: The sole external market-data vendor. Public Spot REST (`api.binance.com/api/v3/...`), USDⓈ-M Futures REST (`fapi.binance.com/fapi/v1/...`), Spot WebSocket (`wss://stream.binance.com:9443/ws`) and Futures WebSocket (`wss://fstream.binance.com/ws`) are consumed by `exchange/spot_client.py`, `exchange/futures_client.py`, `exchange/websocket_manager.py`, and `exchange/market_discovery.py`. No authenticated account or API keys are required for the public endpoints used here.
- Rate limiting: a token-bucket `RateLimiter` tracks Binance `X-MBX-USED-WEIGHT-1M` response headers; when the bucket approaches its limit it proactively throttles further requests.
- Client constraint: only public read-only endpoints are used — no order placement, no private account access. Symbol discovery pulls from both Spot and Futures exchangeInfo endpoints and merges them into a single registry.
- Verify exact endpoint paths and rate-limit header names against the official Binance Spot/Futures API docs.