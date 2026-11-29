from app.security import rate_limiter


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_rate_limit(client):
    old = rate_limiter.limit
    rate_limiter.limit = 3
    try:
        codes = [client.get("/health").status_code for _ in range(4)]
        assert codes == [200, 200, 200, 429]
    finally:
        rate_limiter.limit = old
