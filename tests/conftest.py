from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base, get_db
from app.main import app
from app.security import rate_limiter

HEADERS = {"X-API-Key": "dev-key"}


@pytest.fixture()
def client():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    TestSession = sessionmaker(bind=engine, expire_on_commit=False)

    def override():
        with TestSession() as db:
            yield db

    app.dependency_overrides[get_db] = override
    rate_limiter.hits.clear()
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture()
def eurusd(client):
    r = client.post(
        "/symbols",
        json={"ticker": "EURUSD", "name": "Euro / US Dollar", "asset_class": "forex"},
        headers=HEADERS,
    )
    assert r.status_code == 201
    return r.json()


def make_candles(n, start=1.10, t0=datetime(2026, 1, 1, tzinfo=UTC)):
    candles = []
    for i in range(n):
        p = start + i * 0.001
        candles.append(
            {
                "ts": (t0 + timedelta(days=i)).isoformat(),
                "open": p,
                "high": p + 0.002,
                "low": p - 0.002,
                "close": p + 0.001,
                "volume": 100,
            }
        )
    return candles


def upload(client, candles, ticker="EURUSD", timeframe="D1"):
    body = {"timeframe": timeframe, "candles": candles}
    return client.post(f"/symbols/{ticker}/candles", json=body, headers=HEADERS)
