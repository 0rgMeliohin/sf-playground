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


def _tagged_client() -> TestClient:
    client = TestClient(create_app())
    client.post("/notes", json={"title": "Ship release", "tags": ["work", "urgent"]})
    client.post("/notes", json={"title": "Ship lunch", "tags": ["work"]})
    client.post("/notes", json={"title": "Call", "tags": ["urgent"]})
    return client


def _titles(response) -> list[str]:  # noqa: ANN001
    assert response.status_code == 200
    return [n["title"] for n in response.json()]


def test_repeated_tags_require_all() -> None:
    client = _tagged_client()
    assert _titles(client.get("/notes?tag=work&tag=urgent")) == ["Ship release"]


def test_q_combined_with_tags() -> None:
    client = _tagged_client()
    assert _titles(client.get("/notes?q=ship&tag=work&tag=urgent")) == ["Ship release"]


def test_single_tag() -> None:
    client = _tagged_client()
    assert _titles(client.get("/notes?tag=work")) == ["Ship release", "Ship lunch"]


def test_blank_tag_ignored() -> None:
    client = _tagged_client()
    assert len(_titles(client.get("/notes?tag=%20"))) == 3
    assert len(_titles(client.get("/notes?q=ship&tag=%20"))) == 2
