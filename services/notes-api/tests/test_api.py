from fastapi.testclient import TestClient
from notes_api.app import create_app


def test_crud_and_search() -> None:
    client = TestClient(create_app())
    created = client.post("/notes", json={"title": "Groceries", "body": "milk", "tags": ["home"]})
    assert created.status_code == 201
    note_id = created.json()["id"]
    client.post("/notes", json={"title": "Standup", "tags": ["work"]})

    assert client.get(f"/notes/{note_id}").json()["title"] == "Groceries"
    assert [n["title"] for n in client.get("/notes", params={"tag": "work"}).json()] == ["Standup"]
    assert [n["title"] for n in client.get("/notes", params={"q": "milk"}).json()] == ["Groceries"]

    assert client.delete(f"/notes/{note_id}").status_code == 204
    assert client.get(f"/notes/{note_id}").status_code == 404
    assert client.delete(f"/notes/{note_id}").status_code == 404


def test_validation() -> None:
    client = TestClient(create_app())
    assert client.post("/notes", json={"title": ""}).status_code == 422
