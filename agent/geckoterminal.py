"""GeckoTerminal client — CoinGecko's on-chain (DEX) product.

Public API, no key required. Used for Solana pool data: trending pools,
token info (price, FDV, reserves, volume) and pool detail. This is the
on-chain half of the agent's data; the market half comes from CoinGecko.
"""

import urllib.parse

from . import config
from .http_client import get_json, polite_pause


class GeckoTerminalClient:
    def __init__(self):
        self.base = config.GECKOTERMINAL_BASE

    def _get(self, path, params=None):
        url = self.base + path
        if params:
            url += "?" + urllib.parse.urlencode(params)
        data = get_json(url)
        polite_pause()
        return data

    def trending_pools(self, limit=10):
        """Hottest Solana pools right now (by 24h volume / activity)."""
        data = self._get("/networks/solana/trending_pools")
        return (data.get("data") or [])[:limit]

    def token(self, mint):
        """Token overview on Solana: price, FDV, reserves, volume, top pools."""
        data = self._get(f"/networks/solana/tokens/{mint}")
        return data.get("data") or {}

    def pool(self, pool_address):
        """Pool detail: reserves, volume, price change, transactions."""
        data = self._get(f"/networks/solana/pools/{pool_address}")
        return data.get("data") or {}


def pool_attributes(pool):
    """Flatten a GeckoTerminal pool object into plain fields."""
    attrs = pool.get("attributes") or {}
    relationships = pool.get("relationships") or {}
    base_token = (relationships.get("base_token") or {}).get("data") or {}
    return {
        "address": pool.get("id", "").replace("solana_", ""),
        "name": attrs.get("name"),
        "base_token_id": base_token.get("id"),
        "reserve_usd": _to_float(attrs.get("reserve_in_usd")),
        "volume_24h": _to_float((attrs.get("volume_usd") or {}).get("h24")),
        "price_change_24h": _to_float((attrs.get("price_change_percentage") or {}).get("h24")),
        "transactions_24h": (attrs.get("transactions") or {}).get("h24") or {},
        "pool_created_at": attrs.get("pool_created_at"),
    }


def token_attributes(token):
    """Flatten a GeckoTerminal token object into plain fields."""
    attrs = token.get("attributes") or {}
    vol = attrs.get("volume_usd") or {}
    change = attrs.get("price_change_percentage") or {}
    top_pools = []
    for p in (token.get("relationships") or {}).get("top_pools", {}).get("data") or []:
        top_pools.append(p.get("id", "").replace("solana_", ""))
    return {
        "address": token.get("id", "").replace("solana_", ""),
        "name": attrs.get("name"),
        "symbol": attrs.get("symbol"),
        "price_usd": _to_float(attrs.get("price_usd")),
        "fdv_usd": _to_float(attrs.get("fdv_usd")),
        "market_cap_usd": _to_float(attrs.get("market_cap_usd")),
        "reserve_usd": _to_float(attrs.get("total_reserve_in_usd")),
        "volume_24h": _to_float(vol.get("h24")),
        "price_change_24h": _to_float(change.get("h24")),
        "top_pools": top_pools,
    }


def _to_float(value):
    try:
        return float(value) if value is not None else None
    except (TypeError, ValueError):
        return None
