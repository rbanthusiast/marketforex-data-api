"""Load historical candles from Yahoo Finance into the API.

Usage:
    python scripts/seed.py                       # seeds the live API
    python scripts/seed.py --base-url http://localhost:8000
    python scripts/seed.py --dry-run             # fetch only, print counts

The API key is read from the API_KEY environment variable, or asked for interactively.
Uses only the standard library so it runs without installing anything.
"""

import argparse
import getpass
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import UTC, datetime

DEFAULT_BASE_URL = "https://marketforex-data-api.vercel.app"

SYMBOLS = [
    # (ticker in our API, Yahoo symbol, name, asset class)
    ("EURUSD", "EURUSD=X", "Euro / US Dollar", "forex"),
    ("GBPUSD", "GBPUSD=X", "British Pound / US Dollar", "forex"),
    ("USDJPY", "JPY=X", "US Dollar / Japanese Yen", "forex"),
    ("XAUUSD", "GC=F", "Gold Futures (USD)", "forex"),
]

# (our timeframe, Yahoo interval, Yahoo range)
TIMEFRAMES = [("D1", "1d", "5y"), ("H1", "1h", "60d")]

BATCH_SIZE = 500
USER_AGENT = "Mozilla/5.0 (market-data-api seed script)"


def http(method: str, url: str, body=None, headers=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("User-Agent", USER_AGENT)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return resp.status, json.loads(resp.read() or b"null")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"null")


def fetch_yahoo(symbol: str, interval: str, range_: str) -> list[dict]:
    url = (
        f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
        f"?interval={interval}&range={range_}"
    )
    status, data = http("GET", url)
    if status != 200:
        raise RuntimeError(f"Yahoo returned {status} for {symbol}")
    result = data["chart"]["result"][0]
    quote = result["indicators"]["quote"][0]
    candles = []
    for i, ts in enumerate(result.get("timestamp") or []):
        o, hi, lo, c = (quote[k][i] for k in ("open", "high", "low", "close"))
        if None in (o, hi, lo, c) or min(o, hi, lo, c) <= 0:
            continue
        # Yahoo occasionally reports a high/low that doesn't contain open/close.
        hi, lo = max(hi, o, c), min(lo, o, c)
        candles.append(
            {
                "ts": datetime.fromtimestamp(ts, tz=UTC).isoformat(),
                "open": o,
                "high": hi,
                "low": lo,
                "close": c,
                "volume": quote["volume"][i] or 0,
            }
        )
    return candles


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    base = args.base_url.rstrip("/")

    headers = {}
    if not args.dry_run:
        key = os.environ.get("API_KEY") or getpass.getpass("API key: ")
        headers = {"X-API-Key": key}

    for ticker, yahoo, name, asset_class in SYMBOLS:
        if not args.dry_run:
            body = {"ticker": ticker, "name": name, "asset_class": asset_class}
            status, resp = http("POST", f"{base}/symbols", body, headers)
            if status == 401:
                print("Invalid API key.")
                return 1
            if status not in (201, 409):
                print(f"{ticker}: could not create symbol ({status}): {resp}")
                continue

        for tf, interval, range_ in TIMEFRAMES:
            candles = fetch_yahoo(yahoo, interval, range_)
            if args.dry_run:
                print(f"{ticker} {tf}: {len(candles)} candles")
                continue
            inserted = skipped = 0
            for i in range(0, len(candles), BATCH_SIZE):
                batch = {"timeframe": tf, "candles": candles[i : i + BATCH_SIZE]}
                status, resp = http("POST", f"{base}/symbols/{ticker}/candles", batch, headers)
                if status != 200:
                    print(f"{ticker} {tf}: upload failed ({status}): {resp}")
                    break
                inserted += resp["inserted"]
                skipped += resp["skipped"]
            print(f"{ticker} {tf}: {inserted} inserted, {skipped} already present")

    return 0


if __name__ == "__main__":
    sys.exit(main())
