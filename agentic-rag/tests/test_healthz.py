"""Tests de /healthz y del arranque en modo degradado (Lab Clase 4).

El smoke test del pipeline corre el contenedor sin secretos: la app tiene que
arrancar igual y responder /healthz, sin tocar Postgres ni OpenAI.
"""

from fastapi.testclient import TestClient

from src import main


def test_healthz_sin_lifespan():
    client = TestClient(main.app)
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_arranque_degradado_sin_secretos(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)

    # `with` SI ejecuta el lifespan: antes del cambio esto tiraba RuntimeError.
    with TestClient(main.app) as client:
        health = client.get("/healthz")
        assert health.status_code == 200
        assert health.json() == {"status": "ok", "ready": False}

        chat = client.post("/chat", json={"message": "hola", "thread_id": "t1"})
        assert chat.status_code == 500
