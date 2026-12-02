from fastapi.testclient import TestClient

from app.main import create_app
from app.settings import REPO_ROOT, Settings


def test_apply_free_and_conflict(tmp_path):
    settings = Settings(
        database_url=f"sqlite:///{(tmp_path / 'api.db').as_posix()}",
        calendar_backend="memory",
        seed_dir=str(REPO_ROOT / "data" / "seed"),
        confirm_timeout_seconds=30,
    )
    app = create_app(settings)
    with TestClient(app) as client:
        health = client.get("/api/health")
        assert health.status_code == 200
        created = client.post(
            "/api/apply",
            json={
                "operations": [
                    {
                        "op": "create",
                        "title": "Cafea cu Ana",
                        "start": "2026-12-08T13:00:00+02:00",
                        "end": "2026-12-08T14:00:00+02:00",
                    }
                ],
                "wait": False,
            },
        )
        assert created.status_code == 200
        assert created.json()["status"] == "executed_auto"
        overlap = client.post(
            "/api/apply",
            json={
                "operations": [
                    {
                        "op": "create",
                        "title": "Inot",
                        "start": "2026-12-09T18:10:00+02:00",
                        "end": "2026-12-09T18:50:00+02:00",
                    }
                ],
                "wait": False,
            },
        )
        body = overlap.json()
        assert body["status"] == "pending"
        pending = client.get("/api/pending").json()
        assert pending[0]["message"].startswith("Suprapunere")
        rejected = client.post(f"/api/pending/{body['pending_id']}/reject")
        assert rejected.json()["status"] == "rejected"
        client.post("/api/mode", json={"mode": "reference"})
        asked = client.post(
            "/api/apply",
            json={
                "operations": [
                    {
                        "op": "create",
                        "title": "Liber",
                        "start": "2026-12-12T15:00:00+02:00",
                        "end": "2026-12-12T16:00:00+02:00",
                    }
                ],
                "wait": False,
            },
        )
        assert asked.json()["status"] == "pending"
        assert asked.json()["message"] == "Continui? Da sau nu"
