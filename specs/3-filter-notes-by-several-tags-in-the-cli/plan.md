---
feature: 3
spec_version: 1
spec_sha: 96049f65099a
revision: 1
---

# Plan: Filter notes by several tags

<!-- sf:generated: summary, rebuilt from the task sections below -->
| Task | Kind | Package | Implements | Depends on | Size |
|------|------|---------|------------|------------|------|
| T1 | contract | packages/notes-core | AC-6, AC-7, AC-11 | — | S |
| T2 | code | apps/notes-cli | AC-1, AC-2, AC-3, AC-4, AC-5 | T1 | S |
| T3 | code | services/notes-api | AC-8, AC-9, AC-10 | T1 | S |

```mermaid
graph LR
  T1 --> T2
  T1 --> T3
```

AC coverage: AC-1 ✅ T2 · AC-2 ✅ T2 · AC-3 ✅ T2 · AC-4 ✅ T2 · AC-5 ✅ T2 · AC-6 ✅ T1 · AC-7 ✅ T1 · AC-8 ✅ T3 · AC-9 ✅ T3 · AC-10 ✅ T3 · AC-11 ✅ T1

<!-- /sf:generated -->

## Tasks

### T1: Add `tags` all-match filtering to NoteStore.list
- kind: contract
- package: packages/notes-core
- touches: `packages/notes-core/src/notes_core/store.py`, `packages/notes-core/tests/test_store.py`
- implements: AC-6, AC-7, AC-11
- depends_on: —
- size: S

**Acceptance**
- NoteStore.list and MemoryStore.list accept tag and tags=Sequence[str]|None
- Effective filter is union of tag and tags, each stripped and lowercased, blanks dropped
- Note returned only if it has every effective tag; empty filter returns all ordered by id
- JsonFileStore inherits the behaviour; single-tag and no-tag calls unchanged

**Tests**
- packages/notes-core/tests/test_store.py: tags=[a,b] returns only the [a,b] note
- test_store.py: tag='a' returns [a,b] and [a]
- test_store.py: tags=['  '] returns all; case/duplicate tags handled

### T2: Accept repeated --tag flags in `notes list`
- kind: code
- package: apps/notes-cli
- touches: `apps/notes-cli/src/**`, `apps/notes-cli/tests/test_cli.py`
- implements: AC-1, AC-2, AC-3, AC-4, AC-5
- depends_on: T1
- size: S

**Acceptance**
- `list --tag` uses action=append with default=[]
- list passes tags=args.tag to store.list
- Output format unchanged; no match prints nothing and exits 0
- search command unchanged

**Tests**
- apps/notes-cli/tests/test_cli.py: repeated tags AND, single tag, no tag, no match, case-insensitive duplicate tags

### T3: Accept repeated `tag` query values in GET /notes
- kind: code
- package: services/notes-api
- touches: `services/notes-api/src/**`, `services/notes-api/tests/test_api.py`
- implements: AC-8, AC-9, AC-10
- depends_on: T1
- size: S

**Acceptance**
- Handler declares tag: Annotated[list[str] | None, Query()] = None
- Without q calls s.list(tags=tag)
- With q, filters s.search(q) to notes having every normalized non-blank tag
- Blank tags ignored; NoteOut and other routes unchanged

**Tests**
- services/notes-api/tests/test_api.py: repeated tags, q combined with tags, single tag, blank tag %20 returns all
