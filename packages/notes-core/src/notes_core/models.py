from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from typing import Any


class NoteNotFound(KeyError):
    pass


@dataclass
class Note:
    id: int
    title: str
    body: str = ""
    tags: list[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def __post_init__(self) -> None:
        self.title = self.title.strip()
        if not self.title:
            raise ValueError("title must not be empty")
        self.tags = sorted({t.strip().lower() for t in self.tags if t.strip()})

    def matches(self, query: str) -> bool:
        q = query.lower()
        return q in self.title.lower() or q in self.body.lower() or q in self.tags

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["created_at"] = self.created_at.isoformat()
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Note:
        return cls(**{**data, "created_at": datetime.fromisoformat(data["created_at"])})
