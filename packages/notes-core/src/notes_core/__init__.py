"""Note model and storage shared by the API and the CLI."""

from notes_core.models import Note, NoteNotFound
from notes_core.store import JsonFileStore, MemoryStore, NoteStore

__all__ = ["JsonFileStore", "MemoryStore", "Note", "NoteNotFound", "NoteStore"]
