"""Minimal HTTP helper with polite rate-limit handling.

Every number in this agent comes from a live API call. On 429 / 5xx we
retry with back-off; if the API stays unavailable we fail loudly with a
clear message instead of inventing data.
"""

import json
import time
import urllib.error
import urllib.request

from . import config


class ApiError(Exception):
    """Raised when a live API call fails after retries (no fake fallback)."""


def get_json(url, headers=None):
    """GET url and parse JSON. Retries on 429/5xx with back-off."""
    hdrs = {"User-Agent": config.USER_AGENT, "Accept": "application/json"}
    if headers:
        hdrs.update(headers)
    last_err = None
    for attempt in range(1, config.MAX_RETRIES + 1):
        try:
            req = urllib.request.Request(url, headers=hdrs, method="GET")
            with urllib.request.urlopen(req, timeout=config.REQUEST_TIMEOUT) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            last_err = ApiError(f"HTTP {e.code} from {url}")
            if e.code in (429, 500, 502, 503, 504) and attempt < config.MAX_RETRIES:
                wait = 2 ** attempt
                print(f"  [!] {e.code} from API, retrying in {wait}s (attempt {attempt}/{config.MAX_RETRIES})...")
                time.sleep(wait)
                continue
            raise last_err
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
            last_err = ApiError(f"{type(e).__name__}: {e} (url: {url})")
            if attempt < config.MAX_RETRIES:
                time.sleep(2 ** attempt)
                continue
            raise last_err
    raise last_err


def post_json(url, payload, headers=None, max_retries=None, base_wait=2):
    """POST a JSON-RPC payload (Solana RPC) and parse JSON."""
    data = json.dumps(payload).encode("utf-8")
    hdrs = {
        "User-Agent": config.USER_AGENT,
        "Accept": "application/json",
        "Content-Type": "application/json",
    }
    if headers:
        hdrs.update(headers)
    retries = config.MAX_RETRIES if max_retries is None else max_retries
    last_err = None
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, data=data, headers=hdrs, method="POST")
            with urllib.request.urlopen(req, timeout=config.REQUEST_TIMEOUT) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            last_err = ApiError(f"HTTP {e.code} from {url}")
            if e.code in (429, 500, 502, 503, 504) and attempt < retries:
                time.sleep(base_wait ** attempt)
                continue
            raise last_err
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
            last_err = ApiError(f"{type(e).__name__}: {e} (url: {url})")
            if attempt < retries:
                time.sleep(base_wait ** attempt)
                continue
            raise last_err
    raise last_err


def polite_pause():
    """Small delay between public-API calls to respect rate limits."""
    time.sleep(config.CALL_DELAY_SECONDS)
