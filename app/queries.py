from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Candle


def recent_candles(
    db: Session,
    symbol_id: int,
    timeframe: str,
    limit: int,
    start: datetime | None = None,
    end: datetime | None = None,
) -> list[Candle]:
    """Latest `limit` candles in chronological order.

    Served by the (symbol_id, timeframe, ts) unique index: Postgres walks it
    backwards from the newest row and stops after `limit` rows.
    """
    q = select(Candle).where(Candle.symbol_id == symbol_id, Candle.timeframe == timeframe)
    if start:
        q = q.where(Candle.ts >= start)
    if end:
        q = q.where(Candle.ts <= end)
    rows = db.scalars(q.order_by(Candle.ts.desc()).limit(limit)).all()
    return list(reversed(rows))


def existing_timestamps(db: Session, symbol_id: int, timeframe: str) -> set[datetime]:
    stmt = select(Candle.ts).where(Candle.symbol_id == symbol_id, Candle.timeframe == timeframe)
    return {to_naive_utc(t) for t in db.scalars(stmt).all()}


def to_naive_utc(ts: datetime) -> datetime:
    # SQLite drops tzinfo and Postgres keeps it, so compare timestamps as naive UTC.
    if ts.tzinfo is not None:
        ts = ts.astimezone(UTC).replace(tzinfo=None)
    return ts
