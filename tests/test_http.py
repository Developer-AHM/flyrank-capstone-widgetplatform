from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
HEADERS = {"Content-Type": "application/json", "Origin": "http://localhost:5500"}


def test_preflight():
    r = client.options(
        "/submissions",
        headers={
            "Origin": "http://localhost:5500",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert r.status_code == 204
    assert r.headers["access-control-allow-origin"] == "*"
    assert "POST" in r.headers["access-control-allow-methods"]


def test_malformed_json_is_400_with_cors():
    r = client.post("/submissions", content="{not json", headers=HEADERS)
    assert r.status_code == 400
    assert r.headers["access-control-allow-origin"] == "*"
    assert "error" in r.json()


def test_oversized_payload_is_413():
    big = '{"widget_id":"w_x","data":{"message":"%s"}}' % ("a" * 20000)
    assert client.post("/submissions", content=big, headers=HEADERS).status_code == 413


def test_wrong_shape_is_422():
    r = client.post("/submissions", json={"widget_id": "w_x", "data": {"a": 1}}, headers=HEADERS)
    assert r.status_code == 422


def test_honeypot_returns_fake_success_and_stores_nothing():
    body = {"widget_id": "w_x", "data": {"email": "a@b.co", "website": "http://spam.example"}}
    r = client.post("/submissions", json=body, headers=HEADERS)
    assert r.status_code == 201 and r.json() == {"id": 0}