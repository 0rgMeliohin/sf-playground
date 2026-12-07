from __future__ import annotations

import dataclasses
import json
from collections.abc import Sequence
from pathlib import Path
from typing import Protocol

from notes_core.models import Note, NoteNotFound


class NoteStore(Protocol):
    def add(self, title: str, body: str = "", tags: list[str] | None = None) -> Note: ...
    def get(self, note_id: int) -> Note: ...
    def list(self, tag: str | None = None, tags: Sequence[str] | None = None) -> list[Note]: ...
    def search(self, query: str) -> list[Note]: ...
    def delete(self, note_id: int) -> None: ...
    def update(
        self,
        note_id: int,
        title: str | None = None,
        body: str | None = None,
        tags: Sequence[str] | None = None,
    ) -> Note: ...


class MemoryStore:
    def __init__(self) -> None:
        self._notes: dict[int, Note] = {}
        self._next_id = 1

    def add(self, title: str, body: str = "", tags: list[str] | None = None) -> Note:
        note = Note(id=self._next_id, title=title, body=body, tags=tags or [])
        self._notes[note.id] = note
        self._next_id += 1
        self._changed()
        return note

    def get(self, note_id: int) -> Note:
        try:
            return self._notes[note_id]
        except KeyError:
            raise NoteNotFound(note_id) from None

    def list(self, tag: str | None = None, tags: Sequence[str] | None = None) -> list[Note]:
        given = ([] if tag is None else [tag]) + list(tags or [])
        wanted = {t.strip().lower() for t in given} - {""}
        notes = sorted(self._notes.values(), key=lambda n: n.id)
        return [n for n in notes if wanted.issubset(n.tags)]

    def search(self, query: str) -> list[Note]:
        return [n for n in self.list() if n.matches(query)]

    def delete(self, note_id: int) -> None:
        self.get(note_id)
        del self._notes[note_id]
        self._changed()

    def update(
        self,
        note_id: int,
        title: str | None = None,
        body: str | None = None,
        tags: Sequence[str] | None = None,
    ) -> Note:
        old = self.get(note_id)
        changes: dict[str, object] = {}
        if title is not None:
            changes["title"] = title
        if body is not None:
            changes["body"] = body
        if tags is not None:
            changes["tags"] = list(tags)
        note = dataclasses.replace(old, **changes)
        self._notes[note_id] = note
        self._changed()
        return note

    def _changed(self) -> None:
        """Hook for stores that persist."""


class JsonFileStore(MemoryStore):
    """A MemoryStore saved to a JSON file after every change."""

    def __init__(self, path: Path) -> None:
        super().__init__()
        self.path = path
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            self._notes = {n["id"]: Note.from_dict(n) for n in data["notes"]}
            self._next_id = data["next_id"]

    def _changed(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        data = {"next_id": self._next_id, "notes": [n.to_dict() for n in self.list()]}
        self.path.write_text(json.dumps(data, indent=2), encoding="utf-8")
