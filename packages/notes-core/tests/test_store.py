from pathlib import Path

import pytest
from notes_core import JsonFileStore, MemoryStore, NoteNotFound


def test_add_get_list_delete() -> None:
    store = MemoryStore()
    a = store.add("Groceries", "milk, eggs", tags=["Home", " home ", "shopping"])
    b = store.add("Standup", tags=["work"])
    assert a.tags == ["home", "shopping"]
    assert store.get(b.id) == b
    assert [n.id for n in store.list()] == [a.id, b.id]
    assert store.list(tag="WORK") == [b]
    store.delete(a.id)
    with pytest.raises(NoteNotFound):
        store.get(a.id)


def test_search_matches_title_body_and_tags() -> None:
    store = MemoryStore()
    store.add("Groceries", "milk")
    store.add("Trip", "book hotel", tags=["travel"])
    assert [n.title for n in store.search("MILK")] == ["Groceries"]
    assert [n.title for n in store.search("travel")] == ["Trip"]


def test_empty_title_is_rejected() -> None:
    with pytest.raises(ValueError):
        MemoryStore().add("   ")


def test_json_store_persists(tmp_path: Path) -> None:
    path = tmp_path / "notes.json"
    store = JsonFileStore(path)
    note = store.add("Persist me", tags=["x"])
    reloaded = JsonFileStore(path)
    assert reloaded.get(note.id) == note
    assert reloaded.add("Next").id == note.id + 1


def _tagged_store() -> MemoryStore:
    store = MemoryStore()
    store.add("ab", tags=["a", "b"])
    store.add("a", tags=["a"])
    store.add("bc", tags=["b", "c"])
    return store


def test_list_tags_requires_all() -> None:
    assert [n.title for n in _tagged_store().list(tags=["a", "b"])] == ["ab"]


def test_list_tag_argument_kept() -> None:
    store = _tagged_store()
    assert [n.title for n in store.list(tag="a")] == ["ab", "a"]
    assert [n.title for n in store.list(tag="a", tags=["b"])] == ["ab"]


def test_list_blank_tags_ignored_and_normalized() -> None:
    store = _tagged_store()
    assert len(store.list(tags=["  "])) == 3
    assert len(store.list(tag="", tags=[])) == 3
    assert [n.title for n in store.list(tags=[" A ", "a", "B"])] == ["ab"]


def _edit_store() -> MemoryStore:
    store = MemoryStore()
    store.add("Old", "text", tags=["a"])
    return store


def test_update_changes_only_given_fields() -> None:
    store = _edit_store()
    note = store.update(1, title="New")
    assert (note.title, note.body, note.tags) == ("New", "text", ["a"])
    assert store.get(1) == note


def test_update_keeps_id_created_at_and_position() -> None:
    store = _edit_store()
    store.add("Other")
    before = store.get(1)
    note = store.update(1, body="changed")
    assert note.id == 1
    assert note.created_at == before.created_at
    assert [n.id for n in store.list()] == [1, 2]


def test_update_replaces_and_normalizes_tags() -> None:
    store = _edit_store()
    assert store.update(1, tags=[" B ", "b", "C", " "]).tags == ["b", "c"]


def test_update_can_clear_body_and_tags() -> None:
    note = _edit_store().update(1, body="", tags=[])
    assert note.body == ""
    assert note.tags == []


def test_update_invalid_title_changes_nothing() -> None:
    store = _edit_store()
    with pytest.raises(ValueError, match="title must not be empty"):
        store.update(1, title="   ", tags=["z"])
    assert store.get(1).title == "Old"
    assert store.get(1).tags == ["a"]


def test_update_unknown_id() -> None:
    with pytest.raises(NoteNotFound):
        MemoryStore().update(99, title="x")


def test_json_store_persists_update(tmp_path: Path) -> None:
    path = tmp_path / "notes.json"
    JsonFileStore(path).add("Old")
    JsonFileStore(path).update(1, title="New")
    assert JsonFileStore(path).get(1).title == "New"
