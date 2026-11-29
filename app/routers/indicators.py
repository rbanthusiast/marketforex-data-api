from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.indicators import INDICATORS
from app.queries import recent_candles
from app.routers.symbols import get_symbol_or_404
from app.schemas import IndicatorOut, IndicatorPoint, Timeframe

router = APIRouter(prefix="/symbols/{ticker}/indicators", tags=["indicators"])

# Extra bars loaded before the requested window. EMA and RSI depend on all
# earlier prices, so without warm-up the first returned values would be off.
WARMUP_FACTOR = 10


@router.get("/{name}", response_model=IndicatorOut)
def get_indicator(
    ticker: str,
    name: str,
    timeframe: Timeframe = "D1",
    period: int = Query(14, ge=1, le=500),
    limit: int = Query(500, ge=1, le=5000),
    db: Session = Depends(get_db),
):
    fn = INDICATORS.get(name.lower())
    if not fn:
        raise HTTPException(400, f"Unknown indicator {name!r}. Available: {sorted(INDICATORS)}")
    sym = get_symbol_or_404(db, ticker)

    rows = recent_candles(db, sym.id, timeframe, limit + period * WARMUP_FACTOR)
    values = fn([r.close for r in rows], period)
    points = [IndicatorPoint(ts=r.ts, value=v) for r, v in zip(rows, values, strict=True)]
    return IndicatorOut(
        ticker=sym.ticker,
        timeframe=timeframe,
        indicator=name.lower(),
        period=period,
        points=points[-limit:],
    )
