import pytest

from app.main import create_app


@pytest.fixture()
def client():
    return create_app().test_client()


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.get_json() == {"status": "ok"}


def test_get_item(client):
    assert client.get("/api/items/1").get_json()["name"] == "laptop"


def test_item_not_found(client):
    assert client.get("/api/items/999").status_code == 404


def test_search(client):
    names = [i["name"] for i in client.get("/api/search?q=lap").get_json()]
    assert names == ["laptop"]


def test_sql_injection_payload_is_harmless(client):
    r = client.get("/api/search", query_string={"q": "' OR '1'='1"})
    assert r.status_code == 200
    assert r.get_json() == []


def test_security_headers_present(client):
    h = client.get("/").headers
    for name in (
        "Content-Security-Policy",
        "X-Content-Type-Options",
        "X-Frame-Options",
        "Referrer-Policy",
    ):
        assert name in h
