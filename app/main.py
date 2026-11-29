from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI

from app.db import Base, engine
from app.routers import candles, symbols
from app.security import rate_limiter


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(engine)
    yield


app = FastAPI(
    title="Market Data API",
    version="0.1.0",
    description="OHLCV data for forex & stocks with technical indicators (SMA, EMA, RSI).",
    lifespan=lifespan,
    dependencies=[Depends(rate_limiter)],
)
app.include_router(symbols.router)
app.include_router(candles.router)


@app.get("/health", tags=["meta"])
def health():
    return {"status": "ok"}
