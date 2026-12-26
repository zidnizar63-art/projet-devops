import json
from app import app

client = app.test_client()


def test_health():
    assert client.get("/health").get_json() == {"status": "ok"}


def test_create_list_delete():
    created = client.post("/tasks", json={"title": "demo"})
    assert created.status_code == 201
    task_id = created.get_json()["id"]
    assert any(t["id"] == task_id for t in client.get("/tasks").get_json())
    assert client.delete(f"/tasks/{task_id}").status_code == 204


def test_errors():
    assert client.post("/tasks", json={}).status_code == 400
    assert client.delete("/tasks/999").status_code == 404


def test_metrics():
    assert b"http_requests_total" in client.get("/metrics").data


def test_exception(monkeypatch, caplog):
    monkeypatch.setitem(app.view_functions, "health", lambda: 1 / 0)
    caplog.set_level("INFO")
    assert client.get("/health").status_code == 500
    messages = [r.getMessage() for r in caplog.records]
    logs = [json.loads(m) for m in messages if '"traceback"' in m]
    assert logs and logs[0]["trace_id"]
