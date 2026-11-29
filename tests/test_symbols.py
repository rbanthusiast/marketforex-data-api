from tests.conftest import HEADERS


def test_create_requires_api_key(client):
    r = client.post("/symbols", json={"ticker": "X", "name": "x", "asset_class": "stock"})
    assert r.status_code == 401


def test_wrong_api_key(client):
    r = client.post(
        "/symbols",
        json={"ticker": "X", "name": "x", "asset_class": "stock"},
        headers={"X-API-Key": "wrong"},
    )
    assert r.status_code == 401


def test_list_and_get(client, eurusd):
    assert [s["ticker"] for s in client.get("/symbols").json()] == ["EURUSD"]
    assert client.get("/symbols?asset_class=stock").json() == []
    assert client.get("/symbols/eurusd").status_code == 200  # lookup is case-insensitive
    assert client.get("/symbols/NOPE").status_code == 404


def test_duplicate_ticker(client, eurusd):
    body = {"ticker": "EURUSD", "name": "x", "asset_class": "forex"}
    assert client.post("/symbols", json=body, headers=HEADERS).status_code == 409


def test_invalid_ticker_format(client):
    body = {"ticker": "eur usd", "name": "x", "asset_class": "forex"}
    assert client.post("/symbols", json=body, headers=HEADERS).status_code == 422
