"""SolScreener CLI.

Commands:
  scan    Screen top Solana tokens: live market + pool + on-chain checks,
          score, flags, Markdown report.
  check   Due-diligence memo for one token (ticker/symbol or mint address).
  trending  Quick list of what's trending on CoinGecko right now.

All data is live. If an API is unreachable the command fails loudly —
it never prints invented numbers.
"""

import argparse
import json
import re
import sys
from datetime import datetime, timezone

from . import config
from .coingecko import CoinGeckoClient
from .geckoterminal import GeckoTerminalClient, pool_attributes, token_attributes
from .report import check_memo, fmt_pct, fmt_usd, scan_report
from .scoring import score_token, verdict
from .solana_rpc import SolanaRpc

ATTRIBUTION = "Data: CoinGecko API · GeckoTerminal · Solana RPC (live)"


def _is_mint(value):
    return bool(re.fullmatch(r"[1-9A-HJ-NP-Za-km-z]{32,44}", value or ""))


class Agent:
    def __init__(self):
        self.cg = CoinGeckoClient()
        self.gt = GeckoTerminalClient()
        self.rpc = SolanaRpc()

    # -- enrichment ---------------------------------------------------------
    def enrich(self, market):
        """Add pool + on-chain data to a market dict. Returns result dict."""
        mint = market.get("mint")
        pool = {}
        onchain = None
        if market.get("coin_id") == "solana":
            # Native SOL is not an SPL token: no mint, no authorities.
            onchain = {"native": True, "mint_authority_live": False,
                       "freeze_authority_live": False, "supply": None,
                       "top10_share": None}
        elif mint:
            try:
                gt = self.gt.token(mint)
                pool = token_attributes(gt) if gt else {}
            except Exception as e:
                print(f"  [!] GeckoTerminal token lookup failed for {mint[:8]}…: {e}")
            if config.USE_PRO and pool.get("price_usd") is None:
                # Analyst key unlocks CoinGecko's on-chain price endpoint —
                # use it when GeckoTerminal has no price for this token.
                try:
                    pro_price = self.cg.onchain_token_price(mint)
                    if pro_price is not None:
                        pool["price_usd"] = float(pro_price)
                        pool["price_source"] = "coingecko-pro-onchain"
                except Exception as e:
                    print(f"  [!] Pro on-chain price lookup failed for {mint[:8]}…: {e}")
            try:
                info = self.rpc.mint_info(mint)
            except Exception as e:
                print(f"  [!] Solana mint check failed for {mint[:8]}…: {e}")
                info = None
            if info:
                onchain = dict(info)
                try:
                    holders = self.rpc.top_holders(mint, supply=info.get("supply"))
                    onchain["top10_share"] = holders.get("top10_share")
                except Exception:
                    # Public RPC rate-limits getTokenLargestAccounts; holder
                    # concentration is then unknown (neutral score) — stated
                    # honestly in the output, never guessed.
                    onchain["top10_share"] = None
                    onchain["top10_unavailable"] = True
        score, flags, breakdown = score_token(market, pool, onchain)
        return {
            "symbol": (market.get("symbol") or pool.get("symbol") or "?").upper(),
            "name": market.get("name") or pool.get("name") or "?",
            "mint": mint,
            "market": market,
            "pool": pool,
            "onchain": onchain,
            "score": score,
            "flags": flags,
            "breakdown": breakdown,
            "verdict": verdict(score, flags),
        }

    # -- commands -----------------------------------------------------------
    def cmd_trending(self):
        data = self.cg.trending()
        print("Trending on CoinGecko right now:")
        for i, item in enumerate(data.get("coins", [])[:10], 1):
            it = item["item"]
            d = it.get("data") or {}
            print(f"  {i:>2}. {it['name']} ({it['symbol']})  "
                  f"price {d.get('price', 'n/a')}  "
                  f"24h {d.get('price_change_percentage_24h', {}).get('usd', 'n/a')}%  "
                  f"mcap rank #{it.get('market_cap_rank', 'n/a')}")
        print(ATTRIBUTION)

    def cmd_scan(self, limit, out_path, as_json):
        print(f"SolScreener scan — top {limit} Solana tokens by 24h volume")
        print("Fetching live market data from CoinGecko...")
        markets = self.cg.solana_markets(per_page=limit)
        results = []
        for m in markets:
            market = {
                "coin_id": m.get("id"),
                "symbol": m.get("symbol"),
                "name": m.get("name"),
                "price_usd": m.get("current_price"),
                "market_cap_usd": m.get("market_cap"),
                "volume_24h": m.get("total_volume"),
                "price_change_24h": m.get("price_change_percentage_24h"),
                "price_change_7d": m.get("price_change_percentage_7d_in_currency"),
                "mint": None,
            }
            print(f"  • {market['name']} ({market['symbol']}) — resolving Solana mint...")
            try:
                market["mint"] = self.cg.solana_mint_for(market["coin_id"])
            except Exception as e:
                print(f"    [!] mint lookup failed: {e}")
            results.append(self.enrich(market))
        self._print_table(results)
        if out_path:
            with open(out_path, "w", encoding="utf-8") as f:
                f.write(scan_report(results))
            print(f"\nReport written to {out_path}")
        if as_json:
            print(json.dumps(results, indent=2, default=str))
        print(ATTRIBUTION)
        return results

    def cmd_check(self, query, out_path):
        mint = None
        market = {"symbol": None, "name": None}
        if _is_mint(query):
            mint = query
            print(f"Checking mint {mint} ...")
        else:
            print(f"Resolving '{query}' on CoinGecko...")
            hits = self.cg.search(query).get("coins") or []
            hit = next((h for h in hits if h["symbol"].lower() == query.lower()), hits[0] if hits else None)
            if not hit:
                print(f"Token '{query}' not found on CoinGecko.")
                return None
            market["coin_id"] = hit["id"]
            market["symbol"] = hit["symbol"]
            market["name"] = hit["name"]
            print(f"  Found {hit['name']} ({hit['symbol']}) — id {hit['id']}")
            mint = self.cg.solana_mint_for(hit["id"])
            if not mint:
                print(f"  {hit['name']} has no Solana contract on CoinGecko — cannot check on-chain.")
                return None
            print(f"  Solana mint: {mint}")
            coin = self.cg.coin(hit["id"])
            md = coin.get("market_data") or {}
            market.update({
                "price_usd": (md.get("current_price") or {}).get("usd"),
                "market_cap_usd": (md.get("market_cap") or {}).get("usd"),
                "volume_24h": (md.get("total_volume") or {}).get("usd"),
                "price_change_24h": md.get("price_change_percentage_24h"),
                "price_change_7d": md.get("price_change_percentage_7d"),
            })
        market["mint"] = mint
        result = self.enrich(market)
        self._print_memo(result)
        if out_path:
            with open(out_path, "w", encoding="utf-8") as f:
                f.write(check_memo(result))
            print(f"\nMemo written to {out_path}")
        print(ATTRIBUTION)
        return result

    # -- pretty printing ------------------------------------------------------
    def _print_table(self, results):
        print()
        header = f"{'TOKEN':<14}{'PRICE':>12}{'24H':>9}{'MCAP':>12}{'VOL 24H':>12}{'LIQ':>12}{'TOP10':>7}{'SCORE':>7}  VERDICT"
        print(header)
        print("-" * len(header))
        for r in results:
            m, p, o = r["market"], r["pool"], r["onchain"]
            top10 = o.get("top10_share") if o else None
            print(
                f"{r['symbol'][:13]:<14}"
                f"{fmt_usd(m.get('price_usd', p.get('price_usd'))):>12}"
                f"{fmt_pct(m.get('price_change_24h', p.get('price_change_24h'))):>9}"
                f"{fmt_usd(m.get('market_cap_usd', p.get('market_cap_usd'))):>12}"
                f"{fmt_usd(m.get('volume_24h', p.get('volume_24h'))):>12}"
                f"{fmt_usd(p.get('reserve_usd')):>12}"
                f"{(f'{top10:.0%}') if top10 is not None else 'n/a':>7}"
                f"{(str(r['score'])) if r['score'] is not None else '—':>7}  {r['verdict']}"
            )
        print()
        for r in results:
            for f in r["flags"]:
                icon = {"red": "🔴", "amber": "🟡", "info": "ℹ️"}[f["level"]]
                print(f"  {icon} {r['symbol']}: {f['code']} — {f['detail']}")

    def _print_memo(self, r):
        m, p, o = r["market"], r["pool"], r["onchain"]
        print()
        print(f"=== {r['name']} ({r['symbol']}) ===")
        print(f"Mint: {r['mint']}")
        print(f"Score: {r['score']} / 100 — Verdict: {r['verdict']}")
        print(f"Price: {fmt_usd(m.get('price_usd', p.get('price_usd')))}  "
              f"24h {fmt_pct(m.get('price_change_24h', p.get('price_change_24h')))}  "
              f"7d {fmt_pct(m.get('price_change_7d'))}")
        print(f"Market cap: {fmt_usd(m.get('market_cap_usd', p.get('market_cap_usd')))}  "
              f"Volume 24h: {fmt_usd(m.get('volume_24h', p.get('volume_24h')))}")
        print(f"Top-pool reserves: {fmt_usd(p.get('reserve_usd'))}  "
              f"Pool 24h volume: {fmt_usd(p.get('volume_24h'))}")
        if o:
            print(f"Mint authority: {'LIVE ' + str(o.get('mint_authority')) if o.get('mint_authority_live') else 'revoked ✅'}")
            print(f"Freeze authority: {'LIVE ' + str(o.get('freeze_authority')) if o.get('freeze_authority_live') else 'revoked ✅'}")
            top10_txt = f"{o['top10_share']:.1%}" if o.get('top10_share') is not None else 'n/a'
            print(f"Supply: {o.get('supply')}  Top-10 holders: {top10_txt}")
        print("Breakdown:", ", ".join(f"{k}={v}" for k, v in r["breakdown"].items()))
        for f in r["flags"]:
            icon = {"red": "🔴", "amber": "🟡", "info": "ℹ️"}[f["level"]]
            print(f"  {icon} {f['code']} — {f['detail']}")


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="solscreener",
        description="Solana token screener & due-diligence agent (live CoinGecko + Solana RPC data).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_scan = sub.add_parser("scan", help="Screen top Solana tokens and score them.")
    p_scan.add_argument("--limit", type=int, default=5, help="Tokens to screen (default 5).")
    p_scan.add_argument("--out", help="Write Markdown report to this path.")
    p_scan.add_argument("--json", action="store_true", help="Also dump raw results as JSON.")

    p_check = sub.add_parser("check", help="Due-diligence memo for one token (ticker or mint).")
    p_check.add_argument("query", help="Ticker/symbol (e.g. BONK) or Solana mint address.")
    p_check.add_argument("--out", help="Write Markdown memo to this path.")

    sub.add_parser("trending", help="Show what's trending on CoinGecko right now.")

    args = parser.parse_args(argv)
    agent = Agent()
    try:
        if args.command == "trending":
            agent.cmd_trending()
        elif args.command == "scan":
            agent.cmd_scan(args.limit, args.out, args.json)
        elif args.command == "check":
            agent.cmd_check(args.query, args.out)
    except Exception as e:
        print(f"\n[ERROR] {e}", file=sys.stderr)
        print("Live data was unavailable or incomplete — no figures were invented.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
