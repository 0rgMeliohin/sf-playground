# sf-playground

A small sample monorepo used to test the [Software Factory](https://github.com/ameliohin/sf):
feature issues here are turned into specs, plans, tasks and code PRs by the factory.

## Layout

| Package | Path | Depends on |
|---|---|---|
| `notes-core` | `packages/notes-core` | — |
| `notes-api` | `services/notes-api` (FastAPI) | `notes-core` |
| `notes-cli` | `apps/notes-cli` | `notes-core` |

## Development

```bash
uv sync
uv run pytest
uv run ruff check && uv run ruff format --check
uv run notes --help
uv run fastapi dev services/notes-api/src/notes_api/app.py
```
