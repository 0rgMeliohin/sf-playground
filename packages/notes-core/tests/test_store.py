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
