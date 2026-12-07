---
feature: 13
version: 1
status: draft
risk: low
packages: [apps/notes-cli, packages/notes-core, services/notes-api]
---

# Edit an existing note

## Problem
Users of the `notes` CLI and the notes HTTP API can add, show, list, search and delete notes, but they cannot change a note once it exists. To fix a typo or add a tag, they must delete the note and add a new one. That gives the note a new id and a new `created_at`. The CLI and the API should both be able to edit a note in place.

## Scope
- `notes-core`: a store method `update` that changes the title, body and/or tags of an existing note and persists the change.
- CLI: a new `notes edit ID` command with `--title`, `--body` and repeatable `--tag`.
- API: a new `PATCH /notes/{note_id}` route that applies a partial update.
- Tests for the three packages.

## Non-goals
- Changing `id` or `created_at`. An edit keeps both.
- An `updated_at` field, edit history or undo.
- Adding or removing individual tags (`--add-tag`, `--remove-tag`). Tags are replaced as a set.
- A CLI flag to clear all tags. The API can clear tags with `"tags": []`.
- `PUT /notes/{id}` (full replace).
- Opening an editor, or reading the body from stdin.
- Concurrency control (ETags, version checks).
- Changing `add`, `list`, `search`, `show` or `delete`.

## Behavior
- An edit changes only the fields the caller gives. Fields not given keep their value.
- Title, body and tags follow the existing `Note` rules. The title is stripped and must not be empty. Tags are stripped, lowercased, de-duplicated, sorted, and blanks are dropped. A body may be set to the empty string.
- Giving tags replaces the whole tag set. `--tag a --tag b` makes the note's tags `[a, b]`.
- The edited note keeps its id and `created_at`, and its position in id order. The change is saved to the JSON file before the command returns.
- An edit is all-or-nothing. If any given value is invalid, the note is left unchanged.
- Unknown id: the store raises `NoteNotFound`. The CLI prints `note #<id> not found` to stderr and exits 1, as `show` and `delete` do. The API returns 404 `{"detail": "note not found"}`.
- Empty or whitespace-only title: the CLI prints `title must not be empty` to stderr and exits 1. The API returns 422. The note is unchanged.
- CLI `notes edit ID` with none of `--title`, `--body`, `--tag`: argparse-style usage error (`notes edit: error: give at least one of --title, --body, --tag`), exit code 2. Nothing is saved.
- CLI success prints `updated #<id>` to stdout and exits 0.
- API `PATCH` with a body that has no fields (`{}`) is a no-op. It returns 200 with the unchanged note. A field set to `null` counts as not given.
- A non-integer id is rejected by argparse (CLI) or FastAPI (422), as for the other commands.

## Acceptance criteria

### AC-1: Core updates only the given fields
Given a `MemoryStore` with note #1 titled "Old", body "text", tags `[a]`
When `store.update(1, title="New")` is called
Then it returns a note with title "New", body "text", tags `[a]`, and `store.get(1)` returns the same values

### AC-2: Core keeps id and created_at
Given note #1 in a store with a known `created_at`
When `store.update(1, body="changed")` is called
Then the returned note has `id == 1` and the same `created_at`, and `store.list()` still has one note

### AC-3: Core replaces and normalizes tags
Given note #1 tagged `[a]`
When `store.update(1, tags=[" B ", "b", "C", " "])` is called
Then the note's tags are `["b", "c"]`

### AC-4: Core allows clearing body and tags
Given note #1 with body "text" and tags `[a]`
When `store.update(1, body="", tags=[])` is called
Then the note has an empty body and no tags

### AC-5: Core rejects an invalid title without changing the note
Given note #1 titled "Old" with tags `[a]`
When `store.update(1, title="   ", tags=["z"])` is called
Then `ValueError` is raised, and `store.get(1)` still has title "Old" and tags `[a]`

### AC-6: Core raises for an unknown id
Given an empty store
When `store.update(99, title="x")` is called
Then `NoteNotFound` is raised

### AC-7: JsonFileStore persists the edit
Given a `JsonFileStore` with note #1 saved to a file
When `store.update(1, title="New")` is called and a new `JsonFileStore` is opened on the same file
Then the new store's note #1 has title "New"

### AC-8: CLI edits a note
Given note #1 titled "Old" with body "text" and tags `work`
When the user runs `notes edit 1 --title New --tag a --tag b`
Then stdout is `updated #1` plus a newline, the exit code is 0, and `notes show 1` prints `#1  New` then the body `text`, and `notes list` shows `#1  New  [a, b]`

### AC-9: CLI edits the body only
Given note #1 titled "Old" with tags `work`
When the user runs `notes edit 1 --body "new body"`
Then the exit code is 0, the title and tags are unchanged, and `notes show 1` prints the body `new body`

### AC-10: CLI reports an unknown note
Given no note #5
When the user runs `notes edit 5 --title x`
Then stderr is `note #5 not found` plus a newline, stdout is empty, and the exit code is 1

### AC-11: CLI rejects an empty title
Given note #1 titled "Old"
When the user runs `notes edit 1 --title "  "`
Then stderr is `title must not be empty` plus a newline, the exit code is 1, and the note is unchanged in the file

### AC-12: CLI requires at least one change
Given note #1
When the user runs `notes edit 1`
Then the exit code is 2, stderr contains `give at least one of --title, --body, --tag`, and the note is unchanged

### AC-13: API patches a note
Given note #1 titled "Old" with body "text" and tags `[a]`
When a client sends `PATCH /notes/1` with body `{"title": "New", "tags": ["B"]}`
Then the response is 200 with a `NoteOut` having title "New", body "text", tags `["b"]`, and the original `id` and `created_at`; a following `GET /notes/1` returns the same note

### AC-14: API can clear body and tags
Given note #1 with body "text" and tags `[a]`
When a client sends `PATCH /notes/1` with body `{"body": "", "tags": []}`
Then the response is 200 with body `""` and tags `[]`

### AC-15: API empty patch is a no-op
Given note #1
When a client sends `PATCH /notes/1` with body `{}`
Then the response is 200 with the note unchanged

### AC-16: API returns 404 for an unknown note
Given no note #99
When a client sends `PATCH /notes/99` with body `{"title": "x"}`
Then the response is 404 with body `{"detail": "note not found"}`

### AC-17: API rejects an invalid title
Given note #1 titled "Old"
When a client sends `PATCH /notes/1` with body `{"title": ""}` and again with `{"title": "   "}`
Then both responses are 422 and `GET /notes/1` still returns title "Old"

## Contracts
Core (`packages/notes-core`, `notes_core.store`):
```python
class NoteStore(Protocol):
    def update(
        self,
        note_id: int,
        title: str | None = None,
        body: str | None = None,
        tags: Sequence[str] | None = None,
    ) -> Note: ...
```
- `None` means "leave unchanged". `body=""` and `tags=[]` are real values.
- Raises `NoteNotFound(note_id)` for an unknown id and `ValueError("title must not be empty")` for a blank title. Both are raised before anything is changed.
- Implementation: build the new note with `dataclasses.replace(old, ...)` so `Note.__post_init__` normalizes the values, then store it under the same id and call `self._changed()`. `MemoryStore.update` implements it. `JsonFileStore` inherits it and so persists.
- Returns the updated `Note`.

CLI (`apps/notes-cli`):
```
notes [--file PATH] edit ID [--title TITLE] [--body BODY] [--tag TAG]...
```
- `--title` and `--body` default to `None`. `--tag` uses `action="append"` with `default=None`, so "not given" can be told from "given".
- If all three are `None`, call `edit_parser.error("give at least one of --title, --body, --tag")`.
- Success: stdout `updated #<id>`, exit 0.
- `NoteNotFound`: stderr `note #<id> not found`, exit 1 (existing handler).
- `ValueError`: stderr `title must not be empty`, exit 1.

API (`services/notes-api`):
```
PATCH /notes/{note_id}
Request:  {"title": str | null, "body": str | null, "tags": [str] | null}   (all optional)
200 -> NoteOut (unchanged shape)
404 -> {"detail": "note not found"}
422 -> invalid body (empty or whitespace-only title, wrong types, non-integer id)
```
```python
class NoteUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1)
    body: str | None = None
    tags: list[str] | None = None
```
The handler calls `s.update(note_id, data.title, data.body, data.tags)`. It maps `NoteNotFound` to 404 and `ValueError` to `HTTPException(422, "title must not be empty")`. No existing route changes.

## Affected packages
- `packages/notes-core`: add `update` to the `NoteStore` protocol and to `MemoryStore`. Add store tests, including a `JsonFileStore` persistence test.
- `apps/notes-cli`: add the `edit` subcommand and its error handling. Extend the CLI tests.
- `services/notes-api`: add `NoteUpdate` and `PATCH /notes/{note_id}`. Extend the API tests.

## Risks and rollout
- Compatibility: purely additive. No existing command, route, store method or file format changes. Stored JSON is unchanged because `update` writes the same note shape.
- Any custom `NoteStore` implementation outside this repo must add `update` to satisfy the protocol.
- No migration and no feature flag. The three packages release together because the CLI and the API rely on the new core method. The staging deploy of notes-api picks up the route on its next deploy.
- Risk is low: no authentication, payments, deletion, schema or breaking API change. Edits overwrite data, but only the fields the caller names.
- Assumptions:
  - "Edit" means changing title, body and tags. `id` and `created_at` are immutable.
  - The API uses `PATCH` with partial semantics, which fits the "edit" request better than a full-replace `PUT`.
  - In the CLI, `--tag` replaces all tags rather than adding to them. Clearing tags from the CLI is out of scope.
  - A `null` field in the PATCH body means "not given".
  - A no-op edit is a usage error in the CLI (exit 2) and a harmless 200 in the API.
  - The CLI prints `updated #<id>`, mirroring `added #<id>` and `deleted #<id>`.
  - An empty title in the API gives 422, the same status FastAPI already returns for `POST /notes` with an empty title.
  - The title and tag rules come from `Note`, so they are not re-implemented in the front ends.

## Open questions
