"""Automated tests for the HW-3 Flask application."""

import importlib

import pytest
import redis


class FakeRedis:
    """In-memory Redis substitute for unit tests."""

    def __init__(self, available=True):
        self.data = {}
        self.available = available

    def ping(self):
        if not self.available:
            raise redis.exceptions.ConnectionError("Redis unavailable")
        return True

    def incr(self, key):
        if not self.available:
            raise redis.exceptions.ConnectionError("Redis unavailable")
        self.data[key] = self.data.get(key, 0) + 1
        return self.data[key]


@pytest.fixture
def app_module(monkeypatch):
    monkeypatch.setenv("APP_GREETING", "Hello")
    monkeypatch.setenv("REDIS_HOST", "cache")
    monkeypatch.setenv("REDIS_PORT", "6379")
    monkeypatch.setenv("REDIS_PASSWORD", "demo-test-password")

    import app

    importlib.reload(app)

    monkeypatch.setattr(app, "_redis", FakeRedis())
    monkeypatch.setattr(app.Path, "exists", lambda self: False)

    return app


@pytest.fixture
def client(app_module):
    return app_module.app.test_client()


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_greet_name(client):
    response = client.get("/greet?name=Ada")
    assert response.status_code == 200
    assert response.get_json() == {"message": "Hello, Ada!"}


def test_whoami(client):
    response = client.get("/whoami")
    assert response.status_code == 200
    assert "hostname" in response.get_json()


def test_visit_uses_redis(client):
    assert client.get("/visit").get_json() == {
        "visits": 1,
        "storage": "redis",
    }
    assert client.get("/visit").get_json() == {
        "visits": 2,
        "storage": "redis",
    }


def test_readiness_success(client):
    response = client.get("/ready")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ready"}


def test_readiness_failure(client, app_module):
    app_module._redis.available = False

    response = client.get("/ready")
    assert response.status_code == 503


def test_liveness_without_redis(client, app_module):
    app_module._redis.available = False

    response = client.get("/health")
    assert response.status_code == 200


def test_visit_without_redis(client, app_module):
    app_module._redis.available = False

    response = client.get("/visit")
    assert response.status_code == 503
    assert response.get_json() == {
        "error": "Redis unavailable"
    }


def test_redis_configuration(app_module, monkeypatch):
    captured = {}

    def fake_constructor(**kwargs):
        captured.update(kwargs)
        return FakeRedis()

    monkeypatch.setattr(app_module, "_redis", None)
    monkeypatch.setattr(
        app_module.redis, "Redis", fake_constructor
    )

    app_module.get_redis()

    assert captured["host"] == "cache"
    assert captured["port"] == 6379
    assert captured["password"] == "demo-test-password"


def test_configurable_greeting(app_module, monkeypatch):
    monkeypatch.setattr(app_module, "GREETING", "Welcome")

    client = app_module.app.test_client()
    response = client.get("/greet?name=Ada")

    assert response.get_json() == {
        "message": "Welcome, Ada!"
    }


def test_readiness_disabled(client, app_module, monkeypatch):
    monkeypatch.setattr(
        app_module.Path, "exists", lambda self: True
    )

    assert client.get("/ready").status_code == 404
    assert client.get("/health").status_code == 200