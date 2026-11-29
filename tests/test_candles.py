from tests.conftest import HEADERS, make_candles, upload


def test_upload_twice_skips_duplicates(client, eurusd):
    candles = make_candles(30)
    assert upload(client, candles).json() == {"inserted": 30, "skipped": 0}
    assert upload(client, candles).json() == {"inserted": 0, "skipped": 30}


def test_duplicates_within_one_batch(client, eurusd):
    candle = make_candles(1)[0]
    assert upload(client, [candle, candle]).json() == {"inserted": 1, "skipped": 1}


def test_same_instant_in_another_timezone_is_a_duplicate(client, eurusd):
    candle = make_candles(1)[0]  # 2026-01-01T00:00:00+00:00
    shifted = {**candle, "ts": "2026-01-01T07:00:00+07:00"}
    upload(client, [candle])
    assert upload(client, [shifted]).json() == {"inserted": 0, "skipped": 1}


def test_timeframes_are_stored_separately(client, eurusd):
    candles = make_candles(5)
    upload(client, candles, timeframe="D1")
    assert upload(client, candles, timeframe="H4").json()["inserted"] == 5


def test_returns_latest_candles_in_order(client, eurusd):
    upload(client, make_candles(10))
    rows = client.get("/symbols/EURUSD/candles?limit=3").json()
    assert [r["ts"][:10] for r in rows] == ["2026-01-08", "2026-01-09", "2026-01-10"]


def test_date_range_filter(client, eurusd):
    upload(client, make_candles(10))
    rows = client.get(
        "/symbols/EURUSD/candles?start=2026-01-03T00:00:00Z&end=2026-01-05T00:00:00Z"
    ).json()
    assert [r["ts"][:10] for r in rows] == ["2026-01-03", "2026-01-04", "2026-01-05"]


def test_rejects_high_below_close(client, eurusd):
    bad = make_candles(1)
    bad[0]["high"] = 0.5
    assert upload(client, bad).status_code == 422


def test_rejects_non_positive_prices(client, eurusd):
    bad = make_candles(1)
    bad[0]["low"] = 0
    assert upload(client, bad).status_code == 422


def test_rejects_unknown_timeframe(client, eurusd):
    body = {"timeframe": "M7", "candles": make_candles(1)}
    r = client.post("/symbols/EURUSD/candles", json=body, headers=HEADERS)
    assert r.status_code == 422


def test_unknown_symbol(client):
    assert client.get("/symbols/NOPE/candles").status_code == 404
    assert upload(client, make_candles(1), ticker="NOPE").status_code == 404


def test_upload_requires_api_key(client, eurusd):
    body = {"timeframe": "D1", "candles": make_candles(1)}
    assert client.post("/symbols/EURUSD/candles", json=body).status_code == 401
