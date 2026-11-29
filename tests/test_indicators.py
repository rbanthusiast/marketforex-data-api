import pytest

from app.indicators import ema, rsi, sma


def test_sma():
    assert sma([1, 2, 3, 4, 5], 3) == [None, None, 2.0, 3.0, 4.0]


def test_ema():
    out = ema([1, 2, 3, 4], 2)
    assert out[:2] == [None, 1.5]
    assert out[2] == pytest.approx(3 * 2 / 3 + 1.5 / 3)


def test_rsi_uptrend_is_100():
    assert rsi(list(range(1, 20)), 14)[-1] == 100.0


def test_rsi_flat_is_50():
    assert rsi([5.0] * 20, 14)[-1] == 50.0


def test_rsi_stays_in_range():
    vals = [10, 11, 10.5, 12, 11, 13, 12.5, 12, 14, 13, 15, 14, 13, 16, 15, 17]
    assert all(v is None or 0 <= v <= 100 for v in rsi(vals, 5))


def test_not_enough_data():
    assert rsi([1, 2], 14) == [None, None]
    assert ema([1], 3) == [None]


def test_bad_period():
    with pytest.raises(ValueError):
        sma([1, 2], 0)
