from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.indicators import INDICATORS
from app.models import Candle
from app.routers.symbols import get_symbol_or_404
from app.schemas import (
    CandleBatch,
    CandleOut,
    IndicatorOut,
    IndicatorPoint,
    IngestResult,
    Timeframe,
)
from app.security import require_api_key

router = APIRouter(prefix="/symbols/{ticker}", tags=["candles"])


def _naive(ts: datetime) -> datetime:
    # SQLite drops tzinfo, Postgres keeps it; compare in naive UTC.
    if ts.tzinfo is not None:
        ts = ts.astimezone(UTC).replace(tzinfo=None)
    return ts


def _query(db: Session, symbol_id: int, timeframe: str, start, end, limit: int) -> list[Candle]:
    q = select(Candle).where(Candle.symbol_id == symbol_id, Candle.timeframe == timeframe)
    if start:
        q = q.where(Candle.ts >= start)
    if end:
        q = q.where(Candle.ts <= end)
    rows = db.scalars(q.order_by(Candle.ts.desc()).limit(limit)).all()
    return list(reversed(rows))  # chronological order


@router.get("/candles", response_model=list[CandleOut])
def get_candles(
    ticker: str,
    timeframe: Timeframe = "D1",
    start: datetime | None = None,
    end: datetime | None = None,
    limit: int = Query(500, ge=1, le=5000),
    db: Session = Depends(get_db),
):
    sym = get_symbol_or_404(db, ticker)
    return _query(db, sym.id, timeframe, start, end, limit)


@router.post("/candles", response_model=IngestResult, dependencies=[Depends(require_api_key)])
def ingest_candles(ticker: str, body: CandleBatch, db: Session = Depends(get_db)):
    """Idempotent upload: candles whose (timeframe, ts) already exist are skipped."""
    sym = get_symbol_or_404(db, ticker)
    stmt = select(Candle.ts).where(Candle.symbol_id == sym.id, Candle.timeframe == body.timeframe)
    seen = {_naive(t) for t in db.scalars(stmt).all()}
    inserted = 0
    for c in body.candles:
        key = _naive(c.ts)
        if key in seen:
            continue
        seen.add(key)
        db.add(Candle(symbol_id=sym.id, timeframe=body.timeframe, **c.model_dump()))
        inserted += 1
    db.commit()
    return IngestResult(inserted=inserted, skipped=len(body.candles) - inserted)


@router.get("/indicators/{name}", response_model=IndicatorOut)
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
    # Load extra history so EMA/RSI have warmed up by the first returned point.
    warmup = period * 10
    rows = _query(db, sym.id, timeframe, None, None, limit + warmup)
    values = fn([r.close for r in rows], period)
    points = [IndicatorPoint(ts=r.ts, value=v) for r, v in zip(rows, values, strict=True)]
    return IndicatorOut(
        ticker=sym.ticker,
        timeframe=timeframe,
        indicator=name.lower(),
        period=period,
        points=points[-limit:],
    )
