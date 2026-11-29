# Market Data API

[![CI](https://github.com/rbanthusiast/marketforex-data-api/actions/workflows/ci.yml/badge.svg)](https://github.com/rbanthusiast/marketforex-data-api/actions/workflows/ci.yml)

REST API for storing OHLCV candles (forex, stocks, crypto) and computing technical
indicators on top of them. It is the backend for my trading dashboard project.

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

## Tests

```bash
pytest --cov=app
ruff check .
```

## Design notes

- Rate limiting is in-memory, which is fine for a single instance. Running several
  replicas would need a shared store such as Redis.
- Tables are created on first database access. Alembic migrations are next on the list.

## Roadmap

- [ ] Alembic migrations
- [ ] Scheduled ingestion from a market data provider
- [ ] Redis cache for indicator results
- [ ] MACD and Bollinger Bands
