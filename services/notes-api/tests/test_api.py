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


def _patch_client() -> TestClient:
    client = TestClient(create_app())
    client.post("/notes", json={"title": "Old", "body": "text", "tags": ["a"]})
    return client


def test_patch_updates_given_fields() -> None:
    client = _patch_client()
    before = client.get("/notes/1").json()
    r = client.patch("/notes/1", json={"title": "New", "tags": ["B"]})
    assert r.status_code == 200
    assert r.json() == {
        **before,
        "title": "New",
        "body": "text",
        "tags": ["b"],
    }
    assert client.get("/notes/1").json() == r.json()


def test_patch_clears_body_and_tags() -> None:
    client = _patch_client()
    r = client.patch("/notes/1", json={"body": "", "tags": []})
    assert r.status_code == 200
    assert r.json()["body"] == ""
    assert r.json()["tags"] == []


def test_patch_empty_and_null_are_noops() -> None:
    client = _patch_client()
    before = client.get("/notes/1").json()
    assert client.patch("/notes/1", json={}).json() == before
    r = client.patch("/notes/1", json={"title": None, "body": None, "tags": None})
    assert r.status_code == 200
    assert r.json() == before


def test_patch_unknown_note() -> None:
    r = _patch_client().patch("/notes/99", json={"title": "x"})
    assert r.status_code == 404
    assert r.json() == {"detail": "note not found"}


def test_patch_invalid_title() -> None:
    client = _patch_client()
    for title in ("", "   "):
        assert client.patch("/notes/1", json={"title": title}).status_code == 422
    assert client.get("/notes/1").json()["title"] == "Old"
