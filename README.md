# SolScreener — Solana Token Screener & Due-Diligence Agent

> Built for the **Superteam Earn "Long Tail: AI Agents with Coingecko Data"** track.
> A real agent that screens Solana tokens with **live CoinGecko data** and
> verifies each token **on-chain via Solana RPC** — then scores it and flags
> the risks. No wallet, no signing, no trading. Research only.

**Demo video (92 s):** [watch on YouTube](https://www.youtube.com/watch?v=REPLACE_WITH_UPLOAD) *(upload pending — the mp4 is delivered with this submission for upload)*

## What it does

`scan` — screens the top Solana tokens by 24h volume and scores each 0–100 on
momentum, volume strength, liquidity depth, holder concentration and
mint/freeze-authority security — with a Markdown report.

`check <ticker-or-mint>` — a due-diligence memo for one token: live price,
market cap, volume, top-pool liquidity, mint/freeze authority (read straight
from the mint account on-chain), top-10 holder share, and a verdict.

`trending` — what's trending on CoinGecko right now.

Every number comes from a live API call. If an API is down or rate-limited
the agent says so and degrades gracefully — **it never invents figures**.

## Quick start

```bash
git clone https://github.com/marjafidsid/coingecko-solana-agent.git
cd coingecko-solana-agent
# No dependencies to install — Python 3.10+ standard library only.
python main.py scan --limit 5 --out report.md
python main.py check BONK --out memo-bonk.md
python main.py trending
```

Optional: unlock higher limits and CoinGecko Pro on-chain endpoints with an
API key (the agent works fully without one):

```bash
cp .env.example .env   # then put your key in COINGECKO_API_KEY
```

## Example output (live run, 11 Dec 2026)

```
$ python main.py scan --limit 5

TOKEN                PRICE      24H        MCAP     VOL 24H         LIQ  TOP10  SCORE  VERDICT
USDT                 $1.00   -0.01%    $171.82B     $41.77B     $91.64M    n/a      —  SKIP
USDC                 $1.00   -0.01%    $69.62B     $12.62B    $290.31M    n/a      —  SKIP
SOL                 $57.27   -4.15%     $34.03B      $2.47B         n/a    n/a   60.0  WATCH
USD1                 $1.00   +0.00%      $2.09B    $512.55M     $22.71M    n/a      —  SKIP
CBBTC               $46.8K   -2.31%      $4.99B    $398.99M      $8.90M    n/a   56.1  AVOID

  ℹ️ SOL: NATIVE_ASSET — Native SOL — no mint/freeze authority exists by design.
  🔴 CBBTC: MINT_AUTHORITY_LIVE — Mint authority still live — supply can be inflated.
  🔴 CBBTC: FREEZE_AUTHORITY_LIVE — Freeze authority still live — accounts can be frozen.
```

```
$ python main.py check BONK

=== Bonk (BONK) ===
Score: 71.6 / 100 — Verdict: STRONG
Price: $0.00000185  24h -1.22%  7d -6.39%
Market cap: $162.94M  Volume 24h: $13.96M
Top-pool reserves: $1.30M  Pool 24h volume: $417.6K
Mint authority: revoked ✅
Freeze authority: revoked ✅
```

Full reports from these runs: [`examples/sample-run.md`](examples/sample-run.md),
[`examples/sample-memo-bonk.md`](examples/sample-memo-bonk.md).

## Screenshots

![scan output](screenshots/scan.svg)
![check BONK memo](screenshots/check-bonk.svg)
![sample report](screenshots/report.svg)

## How CoinGecko API is used

CoinGecko data is the core of the product — every score input is a live
CoinGecko figure:

| Endpoint | Used for |
|---|---|
| `GET /api/v3/coins/markets?category=solana-ecosystem` | Top Solana tokens by volume, price, market cap, 24h/7d change |
| `GET /api/v3/search/trending` | What's trending right now |
| `GET /api/v3/search` + `GET /api/v3/coins/{id}` | Ticker → CoinGecko id → Solana mint address (`platforms.solana`) |
| `GET /api/v3/onchain/simple/networks/solana/token_price/{mint}` | Pro-only on-chain price (used automatically when `COINGECKO_API_KEY` is set) |
| GeckoTerminal `GET /networks/solana/trending_pools`, `/networks/solana/tokens/{address}` | Pool reserves, pool volume, token FDV — CoinGecko's on-chain product, public API, no key needed |

Without a key the agent runs on the public API (`api.coingecko.com`);
with `COINGECKO_API_KEY` set it switches to the Pro base URL
(`pro-api.coingecko.com`) with the `x-cg-pro-api-key` header — no code
change needed. Data is attributed wherever shown ("Data: CoinGecko API").

## How Solana is used

Meaningful on-chain verification via the public Solana JSON-RPC endpoint
(read-only — no wallet, no signing, no transactions):

| RPC method | Used for |
|---|---|
| `getAccountInfo` (mint, base64) | Parse the SPL mint account: mint authority, freeze authority, supply, decimals |
| `getTokenLargestAccounts` | Top-20 holders → top-10 concentration share |

The mint/freeze authority flags are the agent's sharpest signal: a token
whose mint authority is still live can have its supply inflated, and a live
freeze authority can freeze holder accounts. Both are read from the mint
account itself, not from any third-party label.

Known limitation: the public RPC rate-limits `getTokenLargestAccounts`
aggressively, so holder concentration is sometimes unavailable — the agent
says so in the output and scores that component neutral instead of guessing.

## Scoring (0–100)

| Component | Max | Inputs (all live) |
|---|---|---|
| Momentum | 25 | 24h + 7d price change |
| Volume strength | 20 | 24h volume / market cap |
| Liquidity depth | 20 | Top-pool reserves (USD) |
| Holder distribution | 20 | Top-10 holder share of supply |
| Security | 15 | Mint authority live? Freeze authority live? |

Verdicts: **STRONG** (≥70, no red flags) · **WATCH** (50–69) ·
**RISKY** (<50 or one red flag) · **AVOID** (≥2 red flags or <40) ·
**SKIP** (stablecoins — nothing to screen).

Flags: `MINT_AUTHORITY_LIVE`, `FREEZE_AUTHORITY_LIVE`,
`TOP10_CONCENTRATION`, `THIN_LIQUIDITY`, `LOW_VOLUME`, `PUMP_ALERT`.

## Project structure

```
main.py                  # entry point (loads .env, runs the CLI)
agent/
  config.py              # env config + scoring thresholds
  http_client.py         # HTTP with retry/back-off; fails loudly, never fakes data
  coingecko.py           # CoinGecko REST client (public + Pro via env key)
  geckoterminal.py       # GeckoTerminal on-chain pools/tokens (public)
  solana_rpc.py          # read-only Solana RPC: mint info + top holders
  scoring.py             # 0–100 score + risk flags
  report.py              # Markdown scan report + due-diligence memo
  cli.py                 # scan / check / trending commands
examples/                # real outputs from live runs (with timestamps)
screenshots/             # terminal screenshots (SVG, rendered from real output)
demo/                    # demo video (mp4, ≤3 min)
```

## Limitations (honest)

- Public CoinGecko tier is rate-limited; a scan of 5 tokens takes ~1 minute
  (polite delays between calls). A Pro/Analyst key makes it faster.
- Public Solana RPC rate-limits holder queries; top-10 share is sometimes
  unavailable (shown as `n/a`, scored neutral).
- Scores are a screening heuristic, not investment advice. Always do your
  own research — the memo links every figure to its source so you can.

## Attribution

Market data provided by [CoinGecko](https://www.coingecko.com/en/api).
Pool data by [GeckoTerminal](https://www.geckoterminal.com/).
On-chain data from the Solana public RPC. Built for the Superteam Earn
Long Tail track — AI Agents with Coingecko Data.

## License

MIT — see [LICENSE](LICENSE). Not financial advice.
