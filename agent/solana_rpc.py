"""Read-only Solana RPC client (public endpoint, no wallet, no signing).

Verifies a token mint on-chain:
- mint authority: still live? (issuer can mint more supply)
- freeze authority: still live? (issuer can freeze holder accounts)
- total supply and decimals
- top-20 holder balances -> top-10 concentration

Mint account layout (SPL Token program):
  bytes 0..4    mint_authority_option (u32, 0 = none)
  bytes 4..36   mint_authority (pubkey, if option != 0)
  bytes 36..44  supply (u64)
  byte  44      decimals (u8)
  byte  45      is_initialized (u8)
  bytes 46..50  freeze_authority_option (u32, 0 = none)
  bytes 50..82  freeze_authority (pubkey, if option != 0)
"""

import base64
import struct
import time

from . import config
from .http_client import post_json


class SolanaRpc:
    def __init__(self, url=None):
        self.urls = [url or config.SOLANA_RPC_URL] + config.SOLANA_RPC_FALLBACKS
        self._req_id = 0

    def _call(self, method, params, retries=2):
        """Try each RPC URL in order; cheap methods retry, expensive ones don't."""
        self._req_id += 1
        payload = {"jsonrpc": "2.0", "id": self._req_id, "method": method, "params": params}
        last_err = None
        for url in self.urls:
            time.sleep(config.RPC_DELAY_SECONDS)
            try:
                resp = post_json(url, payload, max_retries=retries, base_wait=2)
            except Exception as e:
                last_err = e
                continue
            if "error" in resp:
                last_err = RuntimeError(f"Solana RPC error ({method}): {resp['error']}")
                continue
            return resp.get("result")
        raise last_err

    def mint_info(self, mint):
        """Parsed mint account: authorities, supply, decimals."""
        result = self._call(
            "getAccountInfo",
            [mint, {"encoding": "base64", "commitment": "confirmed"}],
        )
        if not result or not result.get("value"):
            return None
        raw = base64.b64decode(result["value"]["data"][0])
        if len(raw) < 82:
            return None
        mint_opt = struct.unpack_from("<I", raw, 0)[0]
        freeze_opt = struct.unpack_from("<I", raw, 46)[0]
        supply_raw = struct.unpack_from("<Q", raw, 36)[0]
        decimals = raw[44]
        mint_auth = _b58(raw[4:36]) if mint_opt else None
        freeze_auth = _b58(raw[50:82]) if freeze_opt else None
        return {
            "mint": mint,
            "mint_authority": mint_auth,
            "mint_authority_live": bool(mint_opt),
            "freeze_authority": freeze_auth,
            "freeze_authority_live": bool(freeze_opt),
            "supply_raw": supply_raw,
            "decimals": decimals,
            "supply": supply_raw / (10 ** decimals) if decimals is not None else None,
        }

    def top_holders(self, mint, supply=None, limit=20):
        """Largest token accounts; returns (top10_share, holders list).

        top10_share is the fraction of total supply held by the 10 largest
        accounts, or None when supply data is unavailable. Supply should be
        passed from mint_info() to avoid an extra RPC call.
        """
        largest = self._call(
            "getTokenLargestAccounts", [mint, {"commitment": "confirmed"}], retries=1
        )
        holders = []
        if largest and largest.get("value"):
            for entry in largest["value"][:limit]:
                holders.append(
                    {
                        "address": entry.get("address"),
                        "amount": float(entry.get("uiAmount") or 0),
                    }
                )
        top10_share = None
        if supply and holders:
            top10 = sum(h["amount"] for h in holders[:10])
            top10_share = top10 / supply if supply > 0 else None
        return {"top10_share": top10_share, "holders": holders, "supply": supply}


_B58_ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def _b58(data: bytes) -> str:
    """Base58-encode raw bytes (Solana addresses)."""
    n = int.from_bytes(data, "big")
    out = ""
    while n > 0:
        n, rem = divmod(n, 58)
        out = _B58_ALPHABET[rem] + out
    leading = len(data) - len(data.lstrip(b"\x00"))
    return "1" * leading + (out or "")
