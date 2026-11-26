"""Интеграционные тесты веб-приложения."""

import pytest

from app import app as flask_app


@pytest.fixture
def client():
    flask_app.config["TESTING"] = True
    with flask_app.test_client() as client:
        yield client


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.get_json()["status"] == "ok"


def test_index_get(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert "Ипотечный калькулятор" in resp.get_data(as_text=True)


def test_index_post_shows_result(client):
    resp = client.post("/", data={"price": 3_000_000, "down": 600_000,
                                  "rate": 12, "years": 10,
                                  "ptype": "annuity"})
    html = resp.get_data(as_text=True)
    assert resp.status_code == 200
    assert "Переплата" in html
    assert "34 433.03" in html


def test_index_post_shows_error(client):
    resp = client.post("/", data={"price": 1_000_000, "down": 2_000_000,
                                  "rate": 12, "years": 10})
    assert "Первоначальный взнос должен быть меньше" in resp.get_data(as_text=True)


def test_api_calculate(client):
    resp = client.post("/api/calculate", json={"price": 3_000_000,
                                               "down": 600_000,
                                               "rate": 12, "years": 10})
    data = resp.get_json()
    assert resp.status_code == 200
    assert data["loan_amount"] == 2_400_000
    assert data["monthly_payment_first"] == pytest.approx(34_433.03, abs=0.01)


def test_api_bad_request(client):
    resp = client.post("/api/calculate", json={"price": -5})
    assert resp.status_code == 400
    assert "error" in resp.get_json()
