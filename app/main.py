from fastapi import Depends, FastAPI

from app.routers import candles, indicators, symbols
from app.security import rate_limiter

app = FastAPI(
    title="Market Data API",
    version="0.1.0",
    description="OHLCV data for forex & stocks with technical indicators (SMA, EMA, RSI).",
    dependencies=[Depends(rate_limiter)],
)
app.include_router(symbols.router)
app.include_router(candles.router)
app.include_router(indicators.router)


@app.get("/health", tags=["meta"])
def health():
    return {"status": "ok"}
