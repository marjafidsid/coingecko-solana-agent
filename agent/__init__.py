"""SolScreener — CoinGecko-powered Solana token screener & due-diligence agent.

Reads live market data from the CoinGecko public REST API (no key needed)
and on-chain pool data from GeckoTerminal (CoinGecko's on-chain product),
then verifies each token on Solana via public read-only RPC.

Stdlib only — no third-party dependencies.
"""
