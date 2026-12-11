"""Scoring and risk flags.

Score is 0–100, built from live numbers only. Every component shows its
inputs in the output so a reader can trace each figure to its source.
Stablecoins are not scored (there is nothing to screen).
"""

from . import config


def score_token(market, pool, onchain):
    """Score one token. market/pool/onchain are dicts (missing keys = None).

    Returns (score, flags, breakdown) where flags is a list of dicts
    {code, level: 'red'|'amber'|'info', detail}.
    """
    flags = []
    breakdown = {}

    symbol = (market.get("symbol") or pool.get("symbol") or "?").upper()
    name = (market.get("name") or pool.get("name") or "").lower()
    price = market.get("price_usd", pool.get("price_usd"))
    change_24h = market.get("price_change_24h", pool.get("price_change_24h"))
    is_stable = (
        symbol.lower() in config.STABLECOINS
        or (
            price is not None and 0.97 <= price <= 1.03
            and change_24h is not None and abs(change_24h) < 0.5
            and ("usd" in symbol.lower() or "dollar" in name or "stable" in name)
        )
    )
    if is_stable:
        flags.append({"code": "STABLECOIN", "level": "info",
                      "detail": "Stablecoin — no momentum/liquidity signal to screen."})
        return None, flags, breakdown
    if symbol.lower() in config.WRAPPED_ASSETS:
        flags.append({"code": "WRAPPED_ASSET", "level": "info",
                      "detail": "Wrapped/pegged representation of another asset — price tracks the underlying."})
    if (onchain or {}).get("native"):
        flags.append({"code": "NATIVE_ASSET", "level": "info",
                      "detail": "Native SOL — no mint/freeze authority exists by design."})

    # --- 1. Momentum (0–25) ------------------------------------------------
    change_7d = market.get("price_change_7d")
    momentum = 12.5  # neutral start
    if change_24h is not None:
        momentum += max(-12.5, min(12.5, change_24h * 0.25))
    if change_7d is not None:
        momentum += max(-6.0, min(6.0, change_7d * 0.10))
    momentum = max(0.0, min(25.0, momentum))
    breakdown["momentum_25"] = round(momentum, 1)

    # --- 2. Volume strength (0–20): 24h volume vs market cap ---------------
    volume = market.get("volume_24h", pool.get("volume_24h"))
    mcap = market.get("market_cap_usd", pool.get("market_cap_usd")) or pool.get("fdv_usd")
    ratio = (volume / mcap) if (volume and mcap and mcap > 0) else None
    vol_score = 10.0
    if ratio is not None:
        if ratio >= 0.20:
            vol_score = 20.0
        elif ratio >= 0.05:
            vol_score = 15.0
        elif ratio >= 0.01:
            vol_score = 10.0
        else:
            vol_score = 4.0
            flags.append({"code": "LOW_VOLUME", "level": "amber",
                          "detail": f"24h volume is only {ratio:.2%} of market cap — thin trading."})
    breakdown["volume_20"] = round(vol_score, 1)

    # --- 3. Liquidity depth (0–20): pool reserves ---------------------------
    reserve = pool.get("reserve_usd")
    liq_score = 10.0
    if reserve is not None:
        if reserve >= 1_000_000:
            liq_score = 20.0
        elif reserve >= 250_000:
            liq_score = 16.0
        elif reserve >= config.MIN_LIQUIDITY_USD:
            liq_score = 11.0
        else:
            liq_score = 3.0
            flags.append({"code": "THIN_LIQUIDITY", "level": "red",
                          "detail": f"Top-pool reserves only ${reserve:,.0f} — easy to move, easy to rug."})
    breakdown["liquidity_20"] = round(liq_score, 1)

    # --- 4. Holder distribution (0–20): top-10 share ------------------------
    top10 = (onchain or {}).get("top10_share")
    holder_score = 10.0
    if top10 is not None:
        if top10 <= 0.20:
            holder_score = 20.0
        elif top10 <= 0.35:
            holder_score = 16.0
        elif top10 <= config.HIGH_CONCENTRATION_TOP10:
            holder_score = 10.0
        elif top10 <= config.CRITICAL_CONCENTRATION_TOP10:
            holder_score = 4.0
        else:
            holder_score = 0.0
        if top10 > config.CRITICAL_CONCENTRATION_TOP10:
            flags.append({"code": "TOP10_CONCENTRATION", "level": "red",
                          "detail": f"Top 10 holders own {top10:.1%} of supply — extreme concentration."})
        elif top10 > config.HIGH_CONCENTRATION_TOP10:
            flags.append({"code": "TOP10_CONCENTRATION", "level": "amber",
                          "detail": f"Top 10 holders own {top10:.1%} of supply."})
    breakdown["holders_20"] = round(holder_score, 1)

    # --- 5. Security (0–15): mint / freeze authority -------------------------
    sec_score = 15.0
    if onchain:
        if onchain.get("mint_authority_live"):
            sec_score -= 8.0
            flags.append({"code": "MINT_AUTHORITY_LIVE", "level": "red",
                          "detail": f"Mint authority still live ({onchain.get('mint_authority')}) — supply can be inflated."})
        if onchain.get("freeze_authority_live"):
            sec_score -= 7.0
            flags.append({"code": "FREEZE_AUTHORITY_LIVE", "level": "red",
                          "detail": f"Freeze authority still live ({onchain.get('freeze_authority')}) — accounts can be frozen."})
    breakdown["security_15"] = round(max(0.0, sec_score), 1)

    # --- Combined flags ------------------------------------------------------
    if (change_24h is not None and change_24h >= config.PUMP_CHANGE_24H
            and (reserve is None or reserve < config.MIN_LIQUIDITY_USD)):
        flags.append({"code": "PUMP_ALERT", "level": "red",
                      "detail": f"Up {change_24h:.0f}% in 24h on thin liquidity — classic pump shape."})

    score = round(momentum + vol_score + liq_score + holder_score + max(0.0, sec_score), 1)
    return score, flags, breakdown


def verdict(score, flags):
    """Human verdict from score + red flags."""
    if score is None:
        return "SKIP"
    reds = [f for f in flags if f["level"] == "red"]
    if reds:
        return "AVOID" if len(reds) >= 2 or score < 40 else "RISKY"
    if score >= 70:
        return "STRONG"
    if score >= 50:
        return "WATCH"
    return "RISKY"
