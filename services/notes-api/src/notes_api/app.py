from datetime import datetime
from typing import Annotated, Self

from fastapi import Depends, FastAPI, HTTPException
from notes_core import MemoryStore, Note, NoteNotFound, NoteStore
from pydantic import BaseModel, Field


class NoteIn(BaseModel):
    title: str = Field(min_length=1)
    body: str = ""
    tags: list[str] = []


class NoteOut(BaseModel):
    id: int
    title: str
    body: str
    tags: list[str]
    created_at: datetime

    @classmethod
    def of(cls, note: Note) -> Self:
        return cls(**note.to_dict())


def create_app(store: NoteStore | None = None) -> FastAPI:
    app = FastAPI(title="Notes API")
    backing = store or MemoryStore()

    def get_store() -> NoteStore:
        return backing

    Store = Annotated[NoteStore, Depends(get_store)]

    @app.post("/notes", status_code=201)
    def add_note(data: NoteIn, s: Store) -> NoteOut:
        return NoteOut.of(s.add(data.title, data.body, data.tags))

    @app.get("/notes")
    def list_notes(s: Store, tag: str | None = None, q: str | None = None) -> list[NoteOut]:
        notes = s.search(q) if q else s.list(tag=tag)
        if q and tag:
            notes = [n for n in notes if tag.lower() in n.tags]
        return [NoteOut.of(n) for n in notes]

    @app.get("/notes/{note_id}")
    def get_note(note_id: int, s: Store) -> NoteOut:
        try:
            return NoteOut.of(s.get(note_id))
        except NoteNotFound:
            raise HTTPException(404, "note not found") from None

    @app.delete("/notes/{note_id}", status_code=204)
    def delete_note(note_id: int, s: Store) -> None:
        try:
            s.delete(note_id)
        except NoteNotFound:
            raise HTTPException(404, "note not found") from None

    return app


app = create_app()
