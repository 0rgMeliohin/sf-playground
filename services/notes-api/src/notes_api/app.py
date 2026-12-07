from datetime import datetime
from typing import Annotated, Self

from fastapi import Depends, FastAPI, HTTPException, Query
from notes_core import MemoryStore, Note, NoteNotFound, NoteStore
from pydantic import BaseModel, Field


class NoteIn(BaseModel):
    title: str = Field(min_length=1)
    body: str = ""
    tags: list[str] = []


class NoteUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1)
    body: str | None = None
    tags: list[str] | None = None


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
    def list_notes(
        s: Store, tag: Annotated[list[str] | None, Query()] = None, q: str | None = None
    ) -> list[NoteOut]:
        if not q:
            return [NoteOut.of(n) for n in s.list(tags=tag)]
        wanted = {t.strip().lower() for t in tag or [] if t.strip()}
        return [NoteOut.of(n) for n in s.search(q) if wanted <= set(n.tags)]

    @app.get("/notes/{note_id}")
    def get_note(note_id: int, s: Store) -> NoteOut:
        try:
            return NoteOut.of(s.get(note_id))
        except NoteNotFound:
            raise HTTPException(404, "note not found") from None

    @app.patch("/notes/{note_id}")
    def update_note(note_id: int, data: NoteUpdate, s: Store) -> NoteOut:
        try:
            return NoteOut.of(s.update(note_id, data.title, data.body, data.tags))
        except NoteNotFound:
            raise HTTPException(404, "note not found") from None
        except ValueError:
            raise HTTPException(422, "title must not be empty") from None

    @app.delete("/notes/{note_id}", status_code=204)
    def delete_note(note_id: int, s: Store) -> None:
        try:
            s.delete(note_id)
        except NoteNotFound:
            raise HTTPException(404, "note not found") from None

    return app


app = create_app()
