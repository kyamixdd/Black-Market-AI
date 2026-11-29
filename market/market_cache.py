"""In-memory market cache for fast access to latest prices, candles, and snapshots."""
from __future__ import annotations

import threading
import math
from datetime import datetime, timezone
from collections import defaultdict

from .candle_manager import CandleManager
from market.data_reliability import MarketDataState, valid_price, valid_volume


class MarketCache:
    def __init__(self):
        self._lock = threading.RLock()
        self._prices: dict[str, dict[str, float]] = defaultdict(dict)  # market -> symbol -> price
        self._volumes: dict[str, dict[str, float]] = defaultdict(dict)
        self._changes: dict[str, dict[str, float]] = defaultdict(dict)
        self._marks: dict[str, dict[str, float]] = defaultdict(dict)
        self._funding: dict[str, dict[str, float]] = defaultdict(dict)
        self._oi: dict[str, dict[str, float]] = defaultdict(dict)
        self._updated_at: dict[str, dict[str, datetime]] = defaultdict(dict)
        self._ticker_updated_at: dict[str, dict[str, datetime]] = defaultdict(dict)
        self._sources: dict[str, dict[str, str]] = defaultdict(dict)
        self._candle_manager = CandleManager()

    @property
    def candle_manager(self) -> CandleManager:
        return self._candle_manager

    def update_price(self, market: str, symbol: str, price: float) -> None:
        with self._lock:
            self._prices[market][symbol] = price

    def update_book_ticker(self, market: str, symbol: str, price: float) -> None:
        """Refresh only the price from a best-bid/ask stream."""
        if not valid_price(price):
            return
        with self._lock:
            self._prices[market][symbol] = float(price)
            now = datetime.now(timezone.utc)
            self._updated_at[market][symbol] = now
            self._ticker_updated_at[market][symbol] = now
            self._sources[market][symbol] = "WEBSOCKET_BOOK"

    def update_ticker(self, market: str, symbol: str, price: float, volume: float, change_pct: float, source: str = "REST") -> None:
        try:
            change_value = float(change_pct)
        except (TypeError, ValueError, OverflowError):
            return
        if not valid_price(price) or not valid_volume(volume) or not math.isfinite(change_value):
            return
        with self._lock:
            self._prices[market][symbol] = float(price)
            self._volumes[market][symbol] = float(volume)
            self._changes[market][symbol] = change_value
            now = datetime.now(timezone.utc)
            self._updated_at[market][symbol] = now
            self._ticker_updated_at[market][symbol] = now
            self._sources[market][symbol] = source.upper()

    def update_mark(self, market: str, symbol: str, mark: float, funding: float | None = None) -> None:
        with self._lock:
            self._marks[market][symbol] = mark
            if funding is not None:
                self._funding[market][symbol] = funding
            self._updated_at[market][symbol] = datetime.now(timezone.utc)

    def update_oi(self, market: str, symbol: str, oi: float) -> None:
        with self._lock:
            self._oi[market][symbol] = oi
            self._updated_at[market][symbol] = datetime.now(timezone.utc)

    def get_price(self, market: str, symbol: str) -> float | None:
        with self._lock:
            return self._prices.get(market, {}).get(symbol)

    def get_volume(self, market: str, symbol: str) -> float | None:
        with self._lock:
            return self._volumes.get(market, {}).get(symbol)

    def get_change(self, market: str, symbol: str) -> float | None:
        with self._lock:
            return self._changes.get(market, {}).get(symbol)

    def get_mark(self, market: str, symbol: str) -> float | None:
        with self._lock:
            return self._marks.get(market, {}).get(symbol)

    def get_funding(self, market: str, symbol: str) -> float | None:
        with self._lock:
            return self._funding.get(market, {}).get(symbol)

    def get_oi(self, market: str, symbol: str) -> float | None:
        with self._lock:
            return self._oi.get(market, {}).get(symbol)

    def get_snapshot(self, market: str, symbol: str) -> dict | None:
        with self._lock:
            price = self._prices.get(market, {}).get(symbol)
            if price is None:
                return None
            return {
                "symbol": symbol,
                "market": market,
                "timestamp": self._ticker_updated_at.get(market, {}).get(symbol),
                "data_source": self._sources.get(market, {}).get(symbol, "UNKNOWN"),
                "price": price,
                "volume_24h": self._volumes.get(market, {}).get(symbol),
                "price_change_24h": self._changes.get(market, {}).get(symbol),
                "mark_price": self._marks.get(market, {}).get(symbol),
                "funding_rate": self._funding.get(market, {}).get(symbol),
                "open_interest": self._oi.get(market, {}).get(symbol),
                "bid_ask_spread": None,
                "orderbook_imbalance": None,
                "regime": "UNKNOWN",
            }

    def get_market_tickers(self, market: str) -> list[dict]:
        with self._lock:
            return [
                {
                    "symbol": symbol,
                    "market": market,
                    "timestamp": self._updated_at.get(market, {}).get(symbol),
                    "price": price,
                    "volume_24h": self._volumes.get(market, {}).get(symbol),
                    "price_change_24h": self._changes.get(market, {}).get(symbol),
                    "mark_price": self._marks.get(market, {}).get(symbol),
                    "funding_rate": self._funding.get(market, {}).get(symbol),
                    "open_interest": self._oi.get(market, {}).get(symbol),
                    "bid_ask_spread": None,
                    "orderbook_imbalance": None,
                    "regime": "UNKNOWN",
                }
                for symbol, price in self._prices.get(market, {}).items()
            ]


    def get_data_status(self, market: str, stale_after_seconds: float = 120.0) -> dict:
        """Return aggregate ticker freshness and source metadata."""
        with self._lock:
            timestamps = self._ticker_updated_at.get(market, {})
            if not timestamps:
                return {"market": market, "state": MarketDataState.UNAVAILABLE.value,
                        "last_success": None, "last_exchange_event": None,
                        "data_source": "NONE", "age_seconds": None}
            # Conservative aggregate: report the OLDEST ticker timestamp, not the
            # newest, so one fresh symbol cannot mask a market-wide stall.
            symbol, timestamp = min(timestamps.items(), key=lambda item: item[1])
            age = max(0.0, (datetime.now(timezone.utc) - timestamp).total_seconds())
            state = (MarketDataState.STALE if age >= stale_after_seconds else
                     MarketDataState.DELAYED if age >= 30 else MarketDataState.LIVE)
            return {"market": market, "state": state.value,
                    "last_success": timestamp.isoformat(), "last_exchange_event": None,
                    "data_source": self._sources.get(market, {}).get(symbol, "UNKNOWN"),
                    "latest_symbol": symbol, "age_seconds": age}

    def top_movers(self, market: str, n: int = 20) -> list[tuple[str, float]]:
        with self._lock:
            items = list(self._changes.get(market, {}).items())
            items.sort(key=lambda kv: abs(kv[1]), reverse=True)
            return items[:n]