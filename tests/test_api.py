from datetime import UTC, datetime, timedelta

from app.security import rate_limiter
from tests.conftest import HEADERS


def make_candles(n, start=1.10):
    t0 = datetime(2026, 1, 1, tzinfo=UTC)
    candles = []
    for i in range(n):
        p = start + i * 0.001
        candles.append(
            {
                "ts": (t0 + timedelta(days=i)).isoformat(),
                "open": p,
                "high": p + 0.002,
                "low": p - 0.002,
                "close": p + 0.001,
                "volume": 100,
            }
        )
    return candles


def upload(client, n):
    body = {"timeframe": "D1", "candles": make_candles(n)}
    return client.post("/symbols/EURUSD/candles", json=body, headers=HEADERS)


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_write_needs_api_key(client):
    r = client.post("/symbols", json={"ticker": "X", "name": "x", "asset_class": "stock"})
    assert r.status_code == 401


def test_symbols(client, eurusd):
    assert client.get("/symbols").json()[0]["ticker"] == "EURUSD"
    assert client.get("/symbols/eurusd").status_code == 200
    assert client.get("/symbols/NOPE").status_code == 404

    dup = {"ticker": "EURUSD", "name": "x", "asset_class": "forex"}
    assert client.post("/symbols", json=dup, headers=HEADERS).status_code == 409


def test_upload_twice_skips_duplicates(client, eurusd):
    assert upload(client, 30).json() == {"inserted": 30, "skipped": 0}
    assert upload(client, 30).json() == {"inserted": 0, "skipped": 30}


def test_candles_are_chronological(client, eurusd):
    upload(client, 10)
    rows = client.get("/symbols/EURUSD/candles?limit=3").json()
    assert len(rows) == 3
    assert rows[0]["ts"] < rows[-1]["ts"]


def test_rejects_invalid_candle(client, eurusd):
    bad = make_candles(1)
    bad[0]["high"] = 0.5
    r = client.post(
        "/symbols/EURUSD/candles", json={"timeframe": "D1", "candles": bad}, headers=HEADERS
    )
    assert r.status_code == 422


def test_indicator(client, eurusd):
    upload(client, 20)
    points = client.get("/symbols/EURUSD/indicators/sma?period=5").json()["points"]
    assert len(points) == 20
    assert points[3]["value"] is None
    assert points[4]["value"] is not None
    assert client.get("/symbols/EURUSD/indicators/macd").status_code == 400


def test_indicator_uses_history_beyond_limit(client, eurusd):
    upload(client, 40)
    points = client.get("/symbols/EURUSD/indicators/rsi?period=14&limit=3").json()["points"]
    assert len(points) == 3
    assert all(p["value"] is not None for p in points)


def test_rate_limit(client):
    old = rate_limiter.limit
    rate_limiter.limit = 3
    try:
        codes = [client.get("/health").status_code for _ in range(4)]
        assert codes == [200, 200, 200, 429]
    finally:
        rate_limiter.limit = old
