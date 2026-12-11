# SolScreener — Solana Token Scan

Generated: 2026-12-11 10:33 UTC · Data: CoinGecko API, GeckoTerminal, Solana RPC (all live, no invented figures)

| # | Token | Price | 24h | 7d | Mkt Cap | Vol 24h | Liquidity | Top-10 | Score | Verdict |
|---|-------|-------|-----|----|---------|---------|-----------|--------|-------|---------|
| 1 | **USDT** (Tether) | $1.00 | -0.01% | +0.08% | $171.82B | $41.77B | $91.64M | n/a | — | **SKIP** |
| 2 | **USDC** (USDC) | $1.00 | -0.01% | +0.06% | $69.62B | $12.62B | $290.31M | n/a | — | **SKIP** |
| 3 | **SOL** (Solana) | $57.27 | -4.15% | -14.41% | $34.03B | $2.47B | n/a | n/a | 60.0 | **WATCH** |
| 4 | **USD1** (USD1) | $1.00 | +0.00% | +0.05% | $2.09B | $512.55M | $22.71M | n/a | — | **SKIP** |
| 5 | **CBBTC** (Coinbase Wrapped BTC) | $46.8K | -2.31% | -8.26% | $4.99B | $398.99M | $8.90M | n/a | 56.1 | **AVOID** |

## Flags & notes

### USDT — Tether
- ℹ️ **STABLECOIN** — Stablecoin — no momentum/liquidity signal to screen.

### USDC — USDC
- ℹ️ **STABLECOIN** — Stablecoin — no momentum/liquidity signal to screen.

### SOL — Solana
- ℹ️ **NATIVE_ASSET** — Native SOL — no mint/freeze authority exists by design.

### USD1 — USD1
- ℹ️ **STABLECOIN** — Stablecoin — no momentum/liquidity signal to screen.

### CBBTC — Coinbase Wrapped BTC
- ℹ️ **WRAPPED_ASSET** — Wrapped/pegged representation of another asset — price tracks the underlying.
- 🔴 **MINT_AUTHORITY_LIVE** — Mint authority still live (CTQE6PMesbH4szKR9Nk5moj9WWUr9MVGP734wYX9wy3p) — supply can be inflated.
- 🔴 **FREEZE_AUTHORITY_LIVE** — Freeze authority still live (DSFAkPhfrSR95J9oq9Sh8rUetbj5vgFmwiSuHw6rAVnz) — accounts can be frozen.

## Sources

- Market data: CoinGecko API (`/coins/markets`, `/search/trending`) — https://www.coingecko.com/en/api
- Pool data: GeckoTerminal (`/networks/solana/trending_pools`, `/networks/solana/tokens/{address}`)
- On-chain verification: Solana JSON-RPC (`getAccountInfo`, `getTokenSupply`, `getTokenLargestAccounts`)

Data provided by CoinGecko. Scores are the agent's own arithmetic on the live figures above.
