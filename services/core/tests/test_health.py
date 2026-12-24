from fastapi.testclient import TestClient
from phoenix_core.api import app


def test_healthz():
    res = TestClient(app).get("/healthz")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_readyz_reports_unavailable_when_postgres_is_down(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://nobody:nobody@127.0.0.1:1/none")
    res = TestClient(app).get("/readyz")
    assert res.status_code == 503
