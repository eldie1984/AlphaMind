import requests
import time
from utils.logger import get_logger

logger = get_logger("coingecko_tool")
BASE = "https://api.coingecko.com/api/v3"


def fetch_price(symbols: list[str]) -> dict:
    """Fetch current USD prices for a list of CoinGecko IDs."""
    ids = ",".join(symbols)
    try:
        resp = requests.get(
            f"{BASE}/simple/price",
            params={"ids": ids, "vs_currencies": "usd"},
            timeout=10,
        )
        resp.raise_for_status()
        logger.info(
            "price_fetched",
            extra={"symbols": symbols, "status": resp.status_code},
        )
        time.sleep(0.5)
        return resp.json()
    except Exception as e:
        logger.error("price_fetch_failed", extra={"error": str(e), "symbols": symbols})
        raise


def fetch_history(symbol: str, days: int = 30) -> dict:
    """Fetch daily OHLCV data for a single CoinGecko ID over N days."""
    try:
        resp = requests.get(
            f"{BASE}/coins/{symbol}/market_chart",
            params={"vs_currency": "usd", "days": days, "interval": "daily"},
            timeout=15,
        )
        resp.raise_for_status()
        data = resp.json()
        prices = data.get("prices", [])
        if not prices:
            return {
                "symbol": symbol,
                "trend": "unknown",
                "change_pct": 0,
                "data_points": 0,
            }

        first, last = prices[0][1], prices[-1][1]
        change_pct = ((last - first) / first) * 100
        trend = (
            "bullish"
            if change_pct > 5
            else "bearish" if change_pct < -5 else "neutral"
        )

        logger.info(
            "history_fetched",
            extra={
                "symbol": symbol,
                "days": days,
                "change_pct": round(change_pct, 2),
            },
        )
        time.sleep(0.5)
        return {
            "symbol": symbol,
            "trend": trend,
            "change_pct": round(change_pct, 2),
            "price_start": round(first, 2),
            "price_end": round(last, 2),
            "data_points": len(prices),
        }
    except Exception as e:
        logger.error("history_fetch_failed", extra={"error": str(e), "symbol": symbol})
        raise
