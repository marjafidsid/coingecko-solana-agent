"""Markdown report writer — every figure traceable to its live source."""

from datetime import datetime, timezone


def fmt_usd(value):
    if value is None:
        return "n/a"
    if value != 0 and abs(value) < 0.01:
        # Small-cap / memecoin prices need more precision than $0.00.
        return f"${value:.8f}".rstrip("0").rstrip(".")
    if abs(value) >= 1_000_000_000:
        return f"${value / 1e9:.2f}B"
    if abs(value) >= 1_000_000:
        return f"${value / 1e6:.2f}M"
    if abs(value) >= 1_000:
        return f"${value / 1e3:.1f}K"
    return f"${value:,.2f}"


def fmt_pct(value):
    if value is None:
        return "n/a"
    return f"{value:+.2f}%"


def flag_line(flag):
    icon = {"red": "🔴", "amber": "🟡", "info": "ℹ️"}[flag["level"]]
    return f"- {icon} **{flag['code']}** — {flag['detail']}"


def scan_report(results, generated_at=None):
    """Full scan report as Markdown."""
    ts = generated_at or datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        "# SolScreener — Solana Token Scan",
        "",
        f"Generated: {ts} · Data: CoinGecko API, GeckoTerminal, Solana RPC (all live, no invented figures)",
        "",
        "| # | Token | Price | 24h | 7d | Mkt Cap | Vol 24h | Liquidity | Top-10 | Score | Verdict |",
        "|---|-------|-------|-----|----|---------|---------|-----------|--------|-------|---------|",
    ]
    for i, r in enumerate(results, 1):
        m, p, o = r["market"], r["pool"], r["onchain"]
        top10 = o.get("top10_share") if o else None
        lines.append(
            f"| {i} | **{r['symbol']}** ({r['name']}) | "
            f"{fmt_usd(m.get('price_usd', p.get('price_usd')))} | "
            f"{fmt_pct(m.get('price_change_24h', p.get('price_change_24h')))} | "
            f"{fmt_pct(m.get('price_change_7d'))} | "
            f"{fmt_usd(m.get('market_cap_usd', p.get('market_cap_usd')))} | "
            f"{fmt_usd(m.get('volume_24h', p.get('volume_24h')))} | "
            f"{fmt_usd(p.get('reserve_usd'))} | "
            f"{f'{top10:.1%}' if top10 is not None else 'n/a'} | "
            f"{r['score'] if r['score'] is not None else '—'} | **{r['verdict']}** |"
        )
    lines += ["", "## Flags & notes", ""]
    any_flags = False
    for r in results:
        if r["flags"]:
            any_flags = True
            lines.append(f"### {r['symbol']} — {r['name']}")
            lines += [flag_line(f) for f in r["flags"]]
            lines.append("")
    if not any_flags:
        lines.append("No risk flags on the tokens screened in this run.")
        lines.append("")
    lines += [
        "## Sources",
        "",
        "- Market data: CoinGecko API (`/coins/markets`, `/search/trending`) — https://www.coingecko.com/en/api",
        "- Pool data: GeckoTerminal (`/networks/solana/trending_pools`, `/networks/solana/tokens/{address}`)",
        "- On-chain verification: Solana JSON-RPC (`getAccountInfo`, `getTokenSupply`, `getTokenLargestAccounts`)",
        "",
        "Data provided by CoinGecko. Scores are the agent's own arithmetic on the live figures above.",
        "",
    ]
    return "\n".join(lines)


def check_memo(result, generated_at=None):
    """Due-diligence memo for a single token."""
    ts = generated_at or datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    r = result
    m, p, o = r["market"], r["pool"], r["onchain"]
    lines = [
        f"# Due-diligence memo — {r['name']} ({r['symbol']})",
        "",
        f"Generated: {ts} · Mint: `{r['mint']}`",
        "",
        f"**Score: {r['score'] if r['score'] is not None else '—'} / 100 — Verdict: {r['verdict']}**",
        "",
        "## Market (CoinGecko)",
        "",
        f"- Price: {fmt_usd(m.get('price_usd', p.get('price_usd')))}",
        f"- 24h change: {fmt_pct(m.get('price_change_24h', p.get('price_change_24h')))}",
        f"- 7d change: {fmt_pct(m.get('price_change_7d'))}",
        f"- Market cap: {fmt_usd(m.get('market_cap_usd', p.get('market_cap_usd')))}",
        f"- 24h volume: {fmt_usd(m.get('volume_24h', p.get('volume_24h')))}",
        f"- CoinGecko id: {m.get('coin_id') or 'n/a'}",
        "",
        "## Liquidity (GeckoTerminal)",
        "",
        f"- Top pool: {p.get('top_pool') or p.get('pool_name') or 'n/a'}",
        f"- Pool reserves: {fmt_usd(p.get('reserve_usd'))}",
        f"- Pool 24h volume: {fmt_usd(p.get('volume_24h'))}",
        "",
        "## On-chain (Solana RPC)",
        "",
    ]
    if o:
        top10_txt = f"{o['top10_share']:.1%}" if o.get('top10_share') is not None else 'n/a'
        lines += [
            f"- Mint authority: {'LIVE — ' + str(o.get('mint_authority')) if o.get('mint_authority_live') else 'revoked/renounced ✅'}",
            f"- Freeze authority: {'LIVE — ' + str(o.get('freeze_authority')) if o.get('freeze_authority_live') else 'revoked/renounced ✅'}",
            f"- Total supply: {o.get('supply') if o.get('supply') is not None else 'n/a'}",
            f"- Top-10 holder share: {top10_txt}",
        ]
    else:
        lines.append("- On-chain check unavailable in this run (RPC unreachable — see console).")
    lines += [
        "",
        "## Score breakdown",
        "",
    ]
    for k, v in r["breakdown"].items():
        lines.append(f"- {k}: {v}")
    lines += [
        "",
        "## Flags",
        "",
    ]
    lines += [flag_line(f) for f in r["flags"]] or ["No risk flags."]
    lines += [
        "",
        "## Sources",
        "",
        "- Market data: CoinGecko API — https://www.coingecko.com/en/api",
        "- Pool data: GeckoTerminal — https://www.geckoterminal.com/",
        "- On-chain verification: Solana JSON-RPC (public endpoint, read-only)",
        "",
        "Data provided by CoinGecko. This memo is research tooling, not financial advice.",
        "",
    ]
    return "\n".join(lines)
