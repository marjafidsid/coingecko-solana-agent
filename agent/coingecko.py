"""CoinGecko REST client.

Works fully on the public API without a key. When COINGECKO_API_KEY is set
(via .env), the client automatically switches to the Pro base URL and
unlocks Pro-only endpoints (on-chain token price/info) — no code change.

Every method returns live data or raises ApiError. Nothing is fabricated.
"""

import urllib.parse

from . import config
from .http_client import get_json, polite_pause


class CoinGeckoClient:
    def __init__(self):
        self.base = config.COINGECKO_BASE
        self.headers = {}
        if config.USE_PRO:
            self.headers["x-cg-pro-api-key"] = config.COINGECKO_API_KEY

    def _get(self, path, params=None):
        url = self.base + path
        if params:
            url += "?" + urllib.parse.urlencode(params)
        data = get_json(url, headers=self.headers)
        polite_pause()
        return data

    def ping(self):
        return self._get("/ping")

    def trending(self):
        """Trending coins (CoinGecko search/trending)."""
        return self._get("/search/trending")

    def solana_markets(self, per_page=10):
        """Top Solana-ecosystem coins by 24h volume."""
        return self._get(
            "/coins/markets",
            {
                "vs_currency": "usd",
                "category": "solana-ecosystem",
                "order": "volume_desc",
                "per_page": per_page,
                "page": 1,
                "price_change_percentage": "24h,7d",
            },
        )

    def search(self, query):
        return self._get("/search", {"query": query})

    def coin(self, coin_id):
        """Full coin record incl. platforms (Solana mint address lives here)."""
        return self._get(
            f"/coins/{coin_id}",
            {
                "localization": "false",
                "tickers": "false",
                "market_data": "true",
                "community_data": "false",
                "developer_data": "false",
                "sparkline": "false",
            },
        )

    def solana_mint_for(self, coin_id):
        """Return the Solana mint address for a CoinGecko coin id, or None."""
        data = self.coin(coin_id)
        platforms = data.get("platforms") or {}
        return platforms.get("solana") or None

    def onchain_token_price(self, mint):
        """Pro-only: live on-chain price for a Solana token.

        Returns None when no Pro key is configured (caller falls back to
        GeckoTerminal). Never raises for the missing-key case.
        """
        if not config.USE_PRO:
            return None
        data = self._get(f"/onchain/simple/networks/solana/token_price/{mint}")
        return data.get("data", {}).get("attributes", {}).get("token_prices", {}).get(mint)
