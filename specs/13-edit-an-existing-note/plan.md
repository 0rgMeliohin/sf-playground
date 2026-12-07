---
feature: 13
spec_version: 1
spec_sha: af79b35e2871
revision: 1
---

# Plan: Edit an existing note

<!-- sf:generated: summary, rebuilt from the task sections below -->
| Task | Kind | Package | Implements | Depends on | Size |
|------|------|---------|------------|------------|------|
| T1 | contract | packages/notes-core | AC-1, AC-2, AC-3, AC-4, AC-5, AC-6, AC-7 | — | S |
| T2 | code | apps/notes-cli | AC-8, AC-9, AC-10, AC-11, AC-12 | T1 | S |
| T3 | code | services/notes-api | AC-13, AC-14, AC-15, AC-16, AC-17 | T1 | S |

```mermaid
graph LR
  T1 --> T2
  T1 --> T3
```

AC coverage: AC-1 ✅ T1 · AC-2 ✅ T1 · AC-3 ✅ T1 · AC-4 ✅ T1 · AC-5 ✅ T1 · AC-6 ✅ T1 · AC-7 ✅ T1 · AC-8 ✅ T2 · AC-9 ✅ T2 · AC-10 ✅ T2 · AC-11 ✅ T2 · AC-12 ✅ T2 · AC-13 ✅ T3 · AC-14 ✅ T3 · AC-15 ✅ T3 · AC-16 ✅ T3 · AC-17 ✅ T3

<!-- /sf:generated -->

## Tasks

### T1: Add NoteStore.update to notes-core
- kind: contract
- package: packages/notes-core
- touches: `packages/notes-core/src/**`, `packages/notes-core/tests/**`
- implements: AC-1, AC-2, AC-3, AC-4, AC-5, AC-6, AC-7
- depends_on: —
- size: S

**Acceptance**
- NoteStore protocol declares update(note_id, title, body, tags) -> Note
- MemoryStore.update uses dataclasses.replace, keeps id/created_at and position, calls self._changed()
- None means unchanged; body='' and tags=[] are applied
- NoteNotFound and ValueError('title must not be empty') are raised before any change
- JsonFileStore inherits update and persists it

**Tests**
- packages/notes-core/tests/test_store.py: update tests for AC-1 to AC-6 on MemoryStore and a JsonFileStore persistence test (AC-7)

### T2: Add `notes edit` command to the CLI
- kind: code
- package: apps/notes-cli
- touches: `apps/notes-cli/src/**`, `apps/notes-cli/tests/**`
- implements: AC-8, AC-9, AC-10, AC-11, AC-12
- depends_on: T1
- size: S

**Acceptance**
- notes [--file PATH] edit ID [--title] [--body] [--tag]... with tag action=append default=None
- No option given: parser error 'give at least one of --title, --body, --tag', exit 2
- Success prints 'updated #<id>' and exits 0
- NoteNotFound gives 'note #<id> not found' on stderr, exit 1; ValueError gives 'title must not be empty', exit 1
- Existing commands unchanged

**Tests**
- apps/notes-cli/tests/test_cli.py: edit tests for AC-8 to AC-12

### T3: Add PATCH /notes/{note_id} to the API
- kind: code
- package: services/notes-api
- touches: `services/notes-api/src/**`, `services/notes-api/tests/**`
- implements: AC-13, AC-14, AC-15, AC-16, AC-17
- depends_on: T1
- size: S

**Acceptance**
- NoteUpdate model with optional title (min_length=1), body, tags
- PATCH calls s.update(note_id, data.title, data.body, data.tags) and returns NoteOut
- NoteNotFound gives 404 {'detail': 'note not found'}; ValueError gives 422
- {} is a no-op returning 200; null fields count as not given
- Existing routes unchanged

**Tests**
- services/notes-api/tests/test_api.py: PATCH tests for AC-13 to AC-17
