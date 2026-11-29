from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Candle
from app.queries import existing_timestamps, recent_candles, to_naive_utc
from app.routers.symbols import get_symbol_or_404
from app.schemas import CandleBatch, CandleOut, IngestResult, Timeframe
from app.security import require_api_key

router = APIRouter(prefix="/symbols/{ticker}/candles", tags=["candles"])


@router.get("", response_model=list[CandleOut])
def get_candles(
    ticker: str,
    timeframe: Timeframe = "D1",
    start: datetime | None = None,
    end: datetime | None = None,
    limit: int = Query(500, ge=1, le=5000),
    db: Session = Depends(get_db),
):
    sym = get_symbol_or_404(db, ticker)
    return recent_candles(db, sym.id, timeframe, limit, start, end)


@router.post("", response_model=IngestResult, dependencies=[Depends(require_api_key)])
def ingest_candles(ticker: str, body: CandleBatch, db: Session = Depends(get_db)):
    """Idempotent upload: candles whose (timeframe, ts) already exist are skipped."""
    sym = get_symbol_or_404(db, ticker)
    seen = existing_timestamps(db, sym.id, body.timeframe)
    inserted = 0
    for c in body.candles:
        key = to_naive_utc(c.ts)
        if key in seen:
            continue
        seen.add(key)
        db.add(Candle(symbol_id=sym.id, timeframe=body.timeframe, **c.model_dump()))
        inserted += 1

    try:
        db.commit()
    except IntegrityError:
        # Another upload inserted the same candles between our read and commit.
        # The unique constraint kept the data clean; the client can safely retry.
        db.rollback()
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Concurrent upload for the same candles, retry"
        ) from None
    return IngestResult(inserted=inserted, skipped=len(body.candles) - inserted)
