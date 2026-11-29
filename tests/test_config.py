import pytest

from app.config import Settings


@pytest.mark.parametrize(
    "url",
    ["postgres://u:p@host:5432/db", "postgresql://u:p@host:5432/db"],
)
def test_postgres_url_uses_psycopg(url):
    assert Settings(database_url=url).database_url == "postgresql+psycopg://u:p@host:5432/db"


def test_other_urls_untouched():
    assert Settings(database_url="sqlite:///x.db").database_url == "sqlite:///x.db"
