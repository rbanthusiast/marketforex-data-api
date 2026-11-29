"""Pure-Python technical indicators (no pandas) so they are easy to unit test."""


def _check(period: int) -> None:
    if period <= 0:
        raise ValueError("period must be positive")


def sma(values: list[float], period: int) -> list[float | None]:
    _check(period)
    out: list[float | None] = []
    window = 0.0
    for i, v in enumerate(values):
        window += v
        if i >= period:
            window -= values[i - period]
        out.append(window / period if i >= period - 1 else None)
    return out


def ema(values: list[float], period: int) -> list[float | None]:
    _check(period)
    out: list[float | None] = [None] * len(values)
    if len(values) < period:
        return out
    k = 2 / (period + 1)
    prev = sum(values[:period]) / period
    out[period - 1] = prev
    for i in range(period, len(values)):
        prev = values[i] * k + prev * (1 - k)
        out[i] = prev
    return out


def _rsi_value(avg_gain: float, avg_loss: float) -> float:
    if avg_loss == 0:
        return 100.0 if avg_gain > 0 else 50.0
    return 100 - 100 / (1 + avg_gain / avg_loss)


def rsi(values: list[float], period: int = 14) -> list[float | None]:
    """Relative Strength Index using Wilder smoothing."""
    _check(period)
    out: list[float | None] = [None] * len(values)
    if len(values) <= period:
        return out
    gains = losses = 0.0
    for i in range(1, period + 1):
        d = values[i] - values[i - 1]
        gains += max(d, 0)
        losses += max(-d, 0)
    avg_g, avg_l = gains / period, losses / period
    out[period] = _rsi_value(avg_g, avg_l)
    for i in range(period + 1, len(values)):
        d = values[i] - values[i - 1]
        avg_g = (avg_g * (period - 1) + max(d, 0)) / period
        avg_l = (avg_l * (period - 1) + max(-d, 0)) / period
        out[i] = _rsi_value(avg_g, avg_l)
    return out


INDICATORS = {"sma": sma, "ema": ema, "rsi": rsi}
