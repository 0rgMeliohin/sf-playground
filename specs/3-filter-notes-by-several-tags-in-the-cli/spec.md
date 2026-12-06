---
feature: 3
version: 1
status: draft
risk: low
packages: [apps/notes-cli, packages/notes-core, services/notes-api]
---

# Filter notes by several tags in the CLI and API

## Problem
Users of the `notes` CLI and the notes HTTP API can filter the note list by only one tag. A user who tags notes with, for example, `work` and `urgent` cannot ask for notes that carry both. They must list one tag and scan the output by eye. The CLI and the API should both accept several tags and return only notes that have all of them.

## Scope
- `notes list` accepts `--tag` more than once. It shows only notes that have every given tag (AND semantics).
- `GET /notes` accepts `tag` more than once (`/notes?tag=a&tag=b`) with the same AND semantics.
- `notes-core` store listing accepts several tags so both front ends share one implementation.
- Tests for the three packages.

## Non-goals
- OR semantics, tag negation, or tag expressions.
- Comma-separated tag values (`--tag a,b`). A comma is an ordinary character in a tag.
- Multiple tags on `notes search`. It has no `--tag` option today.
- Changing how tags are stored, normalized or validated.
- A new tag-listing command or endpoint.
- Changing the output format of `notes list`.

## Behavior
- `notes list` with no `--tag` lists all notes, as today.
- `notes list --tag a` behaves as today.
- `notes list --tag a --tag b` lists only notes whose tags include both `a` and `b`. Extra tags on a note do not exclude it. Notes stay ordered by id.
- Tag matching is case-insensitive and ignores surrounding whitespace. This matches how `Note` normalizes tags (strip, lowercase). Repeated tags (`--tag a --tag A`) count once.
- If no note has all the tags, the output is empty and the exit code is 0.
- `GET /notes?tag=a&tag=b` returns the notes that have both tags, as a JSON list of `NoteOut`. A single `tag` behaves as today, and no `tag` returns all notes.
- When `q` and `tag` are both given, the API returns notes that match `q` and have all the given tags. Today it filters by a single tag the same way.
- A tag that is empty after trimming is ignored. If every given tag is ignored, no tag filter applies. This is a deliberate change from today's `--tag ""`, which matches nothing, because the simplest rule is to treat blank values as absent.
- No new error cases arise. An unknown tag yields an empty result.

## Acceptance criteria

### AC-1: CLI requires all repeated tags
Suppose notes #1 tagged `work`, `urgent`; #2 tagged `work`; #3 tagged `urgent`
When the user runs `notes list --tag work --tag urgent`
Then stdout is exactly `#1  <title>  [urgent, work]` followed by a newline, and the exit code is 0

### AC-2: CLI single tag unchanged
Given the same three notes
When the user runs `notes list --tag work`
Then notes #1 and #2 are listed in id order

### AC-3: CLI no tag lists everything
Given the same three notes
When the user runs `notes list`
Then all three notes are listed

### AC-4: CLI no match gives empty output
Given the same three notes
When the user runs `notes list --tag work --tag missing`
Then stdout is empty and the exit code is 0

### AC-5: Tag matching is case-insensitive and de-duplicated
Given note #1 tagged `work`
When the user runs `notes list --tag WORK --tag work`
Then note #1 is listed

### AC-6: Core store filters by all tags
Given a `MemoryStore` with notes tagged `[a, b]`, `[a]` and `[b, c]`
When `store.list(tags=["a", "b"])` is called
Then only the `[a, b]` note is returned

### AC-7: Core keeps the `tag` argument
Given the same store
When `store.list(tag="a")` is called
Then the `[a, b]` and `[a]` notes are returned

### AC-8: API requires all repeated tags
Given notes tagged `[work, urgent]`, `[work]` and `[urgent]` in the API store
When a client sends `GET /notes?tag=work&tag=urgent`
Then the response is 200 and the body contains only the `[urgent, work]` note

### AC-9: API combines `q` with several tags
Given notes "Ship release" tagged `[work, urgent]` and "Ship lunch" tagged `[work]`
When a client sends `GET /notes?q=ship&tag=work&tag=urgent`
Then the response contains only "Ship release"

### AC-10: API single tag unchanged
Given the notes from AC-8
When a client sends `GET /notes?tag=work`
Then the response contains the `[work, urgent]` and `[work]` notes

### AC-11: Blank tags are ignored
Given any notes
When `store.list(tags=["  "])` is called, or a client sends `GET /notes?tag=%20`
Then all notes are returned

## Contracts
CLI (`apps/notes-cli`, `notes list`):
```
notes [--file PATH] list [--tag TAG]...
```
`--tag` uses argparse `action="append"` with `default=[]`. Output lines are unchanged: `#<id>  <title>  [<tag>, ...]`.

Core (`packages/notes-core`, `notes_core.store`):
```python
class NoteStore(Protocol):
    def list(self, tag: str | None = None, tags: Sequence[str] | None = None) -> list[Note]: ...
```
- The effective filter is the union of `tag` (if not None) and `tags`. Each value is stripped and lowercased, and blanks are dropped.
- A note is returned only if its `tags` contain every effective tag.
- An empty effective filter returns all notes, ordered by id.
- `MemoryStore.list` and `JsonFileStore` (which inherits it) implement this.

API (`services/notes-api`):
```
GET /notes?tag=<t>&tag=<t>...&q=<text>
200 -> list[NoteOut]   (NoteOut unchanged)
```
The handler declares `tag: Annotated[list[str] | None, Query()] = None`. With `q`, the handler takes `s.search(q)` and keeps notes that have every normalized tag. Without `q`, it calls `s.list(tags=tag)`. No other route changes.

## Affected packages
- `packages/notes-core`: extend `NoteStore.list` and `MemoryStore.list` with the `tags` parameter and the all-tags rule. Add store tests.
- `apps/notes-cli`: make `list --tag` repeatable and pass `tags=args.tag` to the store. Extend the CLI tests.
- `services/notes-api`: accept repeated `tag` query values on `GET /notes`, including combined with `q`. Extend the API tests.

## Risks and rollout
- Compatibility: single-tag and no-tag calls behave as before. The `tag` argument of `list` stays, so other `NoteStore` callers keep working. Any custom `NoteStore` implementation outside this repo must add the `tags` parameter.
- No data migration and no feature flag. The three packages release together because the API and CLI both rely on the new core signature.
- Assumptions:
  - Multiple tags mean AND, as the issue states.
  - Blank tags are ignored. Today `--tag ""` matches nothing, so this is a small behavior change.
  - The API query form is the repeated `tag` parameter, which is the usual FastAPI list form. Comma-separated values are not supported.
  - `notes search` is unchanged.
  - The API keeps combining `q` and `tag` in the handler rather than adding a search parameter to the store.
- Risk is low: read-only filtering with no auth, deletion, schema or breaking API change.

## Open questions
