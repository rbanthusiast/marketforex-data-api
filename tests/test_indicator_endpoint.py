import pytest

from app.indicators import rsi
from tests.conftest import make_candles, upload


def test_sma_points_line_up_with_candles(client, eurusd):
    upload(client, make_candles(20))
    points = client.get("/symbols/EURUSD/indicators/sma?period=5").json()["points"]
    assert len(points) == 20
    assert points[3]["value"] is None
    assert points[4]["value"] is not None


def test_small_limit_still_uses_earlier_history(client, eurusd):
    upload(client, make_candles(40))
    points = client.get("/symbols/EURUSD/indicators/rsi?period=14&limit=3").json()["points"]
    assert len(points) == 3
    assert all(p["value"] is not None for p in points)


def test_matches_direct_calculation(client, eurusd):
    candles = make_candles(60)
    upload(client, candles)
    api = client.get("/symbols/EURUSD/indicators/rsi?period=14&limit=60").json()["points"]
    expected = rsi([c["close"] for c in candles], 14)
    assert [p["value"] for p in api] == pytest.approx(expected, nan_ok=True)


def test_unknown_indicator(client, eurusd):
    assert client.get("/symbols/EURUSD/indicators/macd").status_code == 400
