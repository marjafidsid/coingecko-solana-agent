"""Configuration — all tunables live here, overridable via environment.

API keys are NEVER hard-coded. Set COINGECKO_API_KEY in a local .env file
(see .env.example) to unlock CoinGecko Pro endpoints (higher limits,
on-chain token endpoints). The agent works fully without a key on the
public API.
"""

import os

# --- CoinGecko -----------------------------------------------------------
# Public API works without a key. When COINGECKO_API_KEY is set we switch to
# the Pro base URL + header automatically — no code change needed.
COINGECKO_API_KEY = os.environ.get("COINGECKO_API_KEY", "").strip()
COINGECKO_PUBLIC_BASE = "https://api.coingecko.com/api/v3"
COINGECKO_PRO_BASE = "https://pro-api.coingecko.com/api/v3"
COINGECKO_BASE = COINGECKO_PRO_BASE if COINGECKO_API_KEY else COINGECKO_PUBLIC_BASE
USE_PRO = bool(COINGECKO_API_KEY)

# GeckoTerminal is CoinGecko's on-chain product; its public API needs no key.
GECKOTERMINAL_BASE = "https://api.geckoterminal.com/api/v2"

# --- Solana --------------------------------------------------------------
# Public RPC endpoints tried in order (read-only calls only). The public
# mainnet-beta endpoint rate-limits getTokenLargestAccounts aggressively;
# the agent degrades gracefully when holder data is unavailable.
SOLANA_RPC_URL = os.environ.get(
    "SOLANA_RPC_URL", "https://api.mainnet-beta.solana.com"
)
SOLANA_RPC_FALLBACKS = [
    u for u in os.environ.get(
        "SOLANA_RPC_FALLBACKS", "https://solana-rpc.publicnode.com"
    ).split(",") if u.strip()
]

# --- HTTP ----------------------------------------------------------------
USER_AGENT = "SolScreener/1.0 (Superteam Earn Long Tail; +https://github.com/marjafidsid/coingecko-solana-agent)"
REQUEST_TIMEOUT = 20
# Public CoinGecko tier is rate-limited; be polite and never hammer it.
CALL_DELAY_SECONDS = 0.35
# Public Solana RPC rate-limits bursts too; pause between RPC calls.
RPC_DELAY_SECONDS = 0.4
MAX_RETRIES = 3

# --- Scoring thresholds --------------------------------------------------
MIN_LIQUIDITY_USD = 50_000        # below this -> THIN_LIQUIDITY flag
HIGH_CONCENTRATION_TOP10 = 0.50   # top-10 holders own >50% -> flag
CRITICAL_CONCENTRATION_TOP10 = 0.80
PUMP_CHANGE_24H = 50.0            # +50% in 24h with thin liquidity -> PUMP_ALERT
LOW_VOLUME_MCAP_RATIO = 0.01      # 24h volume < 1% of market cap -> LOW_VOLUME

STABLECOINS = {"usdt", "usdc", "dai", "usde", "fdusd", "tusd", "usdp", "pyusd",
               "usd1", "usdx", "usd0", "usdt0", "usdb", "usda"}
WRAPPED_ASSETS = {"wbtc", "cbbtc", "weth", "wsol", "wsteth", "weeth"}
