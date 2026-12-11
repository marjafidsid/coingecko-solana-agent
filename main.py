#!/usr/bin/env python3
"""SolScreener — CoinGecko-powered Solana token screener & due-diligence agent.

Usage:
    python main.py scan [--limit N] [--out report.md] [--json]
    python main.py check <ticker-or-mint> [--out memo.md]
    python main.py trending

Stdlib only. Optional COINGECKO_API_KEY via environment (see .env.example)
unlocks CoinGecko Pro endpoints; the agent works fully without a key.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def _load_dotenv():
    """Tiny .env parser (no dependency). Never commit a real .env."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8", errors="ignore") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip())


_load_dotenv()

from agent.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
