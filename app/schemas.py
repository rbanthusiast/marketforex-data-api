from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Timeframe = Literal["M1", "M5", "M15", "M30", "H1", "H4", "D1", "W1", "MN1"]


class SymbolIn(BaseModel):
    ticker: str = Field(min_length=1, max_length=20, pattern=r"^[A-Z0-9.\-/]+$")
    name: str = Field(min_length=1, max_length=100)
    asset_class: Literal["forex", "stock", "crypto"]


class SymbolOut(SymbolIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


class CandleIn(BaseModel):
    ts: datetime
    open: float = Field(gt=0)
    high: float = Field(gt=0)
    low: float = Field(gt=0)
    close: float = Field(gt=0)
    volume: float = Field(default=0, ge=0)

    @model_validator(mode="after")
    def check_range(self):
        if self.low > min(self.open, self.close) or self.high < max(self.open, self.close):
            raise ValueError("high/low must contain open and close")
        return self


class CandleOut(CandleIn):
    model_config = ConfigDict(from_attributes=True)


class CandleBatch(BaseModel):
    timeframe: Timeframe
    candles: list[CandleIn] = Field(min_length=1, max_length=5000)


class IngestResult(BaseModel):
    inserted: int
    skipped: int


class IndicatorPoint(BaseModel):
    ts: datetime
    value: float | None


class IndicatorOut(BaseModel):
    ticker: str
    timeframe: Timeframe
    indicator: str
    period: int
    points: list[IndicatorPoint]
