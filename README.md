# Market Data API

[![CI](https://github.com/rbanthusiast/marketforex-data-api/actions/workflows/ci.yml/badge.svg)](https://github.com/rbanthusiast/marketforex-data-api/actions/workflows/ci.yml)

REST API for storing OHLCV candles (forex, stocks, crypto) and computing technical
indicators on top of them. It is the backend for my
[forex dashboard](https://github.com/rbanthusiast/marketforex-dashboard).

Built with FastAPI, SQLAlchemy 2 and PostgreSQL.

Live demo: https://marketforex-data-api.vercel.app/docs

## Features

- Symbols and candles across timeframes (M1 to MN1)
- Idempotent bulk upload: re-sending the same candles does not create duplicates
- Indicators: SMA, EMA, RSI (Wilder), implemented without pandas
- API key on write endpoints, per-IP rate limiting
- Input validation (e.g. `high`/`low` must contain `open`/`close`)
- Tests and lint run in GitHub Actions on Python 3.11 and 3.12

## Running locally

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
uvicorn app.main:app --reload
```

Docs are at http://localhost:8000/docs.

With Docker (API + Postgres):

```bash
docker compose up --build
```

## Example

```bash
curl -X POST localhost:8000/symbols -H "X-API-Key: dev-key" \
  -H "Content-Type: application/json" \
  -d '{"ticker": "EURUSD", "name": "Euro / US Dollar", "asset_class": "forex"}'

curl "localhost:8000/symbols/EURUSD/candles?timeframe=D1&limit=100"
curl "localhost:8000/symbols/EURUSD/indicators/rsi?period=14"
```

## Sample data

`scripts/seed.py` loads daily (5 years) and hourly (60 days) candles for EURUSD, GBPUSD,
USDJPY and XAUUSD from Yahoo Finance. It only uses the standard library and is safe to
re-run, since existing candles are skipped.

```bash
python scripts/seed.py                                  # live API, asks for the key
python scripts/seed.py --base-url http://localhost:8000
```

## Endpoints

| Method | Path | Auth |
|---|---|---|
| GET | `/health` | |
| GET | `/symbols` | |
| POST | `/symbols` | API key |
| GET | `/symbols/{ticker}` | |
| GET | `/symbols/{ticker}/candles` | |
| POST | `/symbols/{ticker}/candles` | API key |
| GET | `/symbols/{ticker}/indicators/{sma,ema,rsi}` | |

## Deployment

The API runs on Vercel as a Python serverless function (`api/index.py`), with a managed
Postgres database on Neon. Vercel deploys every push to `main`. `DATABASE_URL` and
`API_KEY` are set as Vercel environment variables.

The Docker setup is kept for local development and for hosts that run containers.

## Project layout

```
app/
  main.py          app setup and router registration
  config.py        settings from environment variables
  db.py            engine, session, lazy table creation
  models.py        SQLAlchemy tables
  schemas.py       request/response models and candle validation
  queries.py       candle queries shared by the routers
  indicators.py    SMA, EMA, RSI (pure functions, no database or HTTP)
  security.py      API key check and rate limiter
  routers/         symbols, candles, indicators endpoints
api/index.py       Vercel entrypoint
scripts/seed.py    loads historical data from Yahoo Finance
tests/             unit tests for indicators, API tests per router
```

## Tests

```bash
pytest --cov=app
ruff check .
```

The API tests run against an in-memory SQLite database. They cover validation, duplicate
handling (including the same instant sent with a different UTC offset), date filtering,
auth, rate limiting, and check that the indicator endpoint returns the same values as the
indicator functions called directly.

## Design decisions

**PostgreSQL in production, SQLite in tests.** Candles are queried by symbol, timeframe and
time range, which a B-tree index handles well, and Postgres gives a managed, concurrent
database for the deployed API. SQLite keeps the tests fast and dependency-free. The cost is
that the two behave differently in places: SQLite drops timezone info, so timestamps are
compared as naive UTC (`queries.to_naive_utc`).

**Duplicates are prevented twice.** The upload endpoint skips candles whose
`(symbol, timeframe, ts)` already exists, which makes re-running an import safe. A unique
constraint on the same columns is the real guarantee: if two uploads race, the second
commit fails and the API returns 409 instead of storing duplicates.

**One index serves the main query.** The unique constraint creates an index on
`(symbol_id, timeframe, ts)`, which matches "latest N candles for a symbol and timeframe"
(`ORDER BY ts DESC LIMIT N`), so Postgres can read it backwards and stop early.

**Indicators are plain functions.** `indicators.py` takes a list of closes and returns a
list of values. It has no database or HTTP code, so it is unit tested directly, and the
endpoint only loads data and formats the response.

**Indicators load extra history.** EMA and RSI depend on every earlier price. The endpoint
loads `period * 10` extra candles before the requested window so the first returned value
has settled, instead of returning `null` or a value computed from too little data.

**Invalid candles are rejected, not repaired.** Prices must be positive and `high`/`low`
must contain `open` and `close`. Fixing bad data is the importer's job (`scripts/seed.py`
skips bars with missing prices), so the API never stores a value nobody sent.

**Sync endpoints.** The handlers are regular `def` functions using synchronous SQLAlchemy;
FastAPI runs them in a thread pool. At this scale that is simpler than an async driver and
fast enough.

**Known limitations.** The rate limiter keeps counts in memory, so on serverless each
instance has its own counter; a shared store such as Redis would be needed to enforce a
global limit. Tables are created on first access rather than through migrations.

## Roadmap

- [ ] Alembic migrations
- [ ] Scheduled ingestion from a market data provider
- [ ] Redis cache for indicator results
- [ ] MACD and Bollinger Bands
