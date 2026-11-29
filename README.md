# Market Data API

[![CI](https://github.com/rbanthusiast/marketforex-data-api/actions/workflows/ci.yml/badge.svg)](https://github.com/rbanthusiast/marketforex-data-api/actions/workflows/ci.yml)

REST API for storing OHLCV candles (forex, stocks, crypto) and computing technical
indicators on top of them. It is the backend for my trading dashboard project.

Built with FastAPI, SQLAlchemy 2 and PostgreSQL.

Live demo: https://rbanthusiast-marketforex-data-api.hf.space/docs (free hosting, the first
request after a long idle period can take a moment while the container starts)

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

Every push to `main` that passes the test and Docker jobs is deployed to a Hugging Face
Space (Docker runtime) by the `deploy` job in `.github/workflows/ci.yml`. The database is
a managed Postgres instance on Neon. `DATABASE_URL` and `API_KEY` are stored as Space
secrets, and the workflow needs an `HF_TOKEN` repository secret.

## Tests

```bash
pytest --cov=app
ruff check .
```

## Design notes

- Rate limiting is in-memory, which is fine for a single instance. Running several
  replicas would need a shared store such as Redis.
- Tables are created on startup. Alembic migrations are next on the list.

## Roadmap

- [ ] Alembic migrations
- [ ] Scheduled ingestion from a market data provider
- [ ] Redis cache for indicator results
- [ ] MACD and Bollinger Bands
