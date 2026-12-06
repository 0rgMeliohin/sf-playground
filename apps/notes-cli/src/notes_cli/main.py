from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from notes_core import JsonFileStore, NoteNotFound

DEFAULT_PATH = Path("~/.local/share/notes/notes.json")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="notes")
    parser.add_argument("--file", type=Path, default=None, help="notes file")
    sub = parser.add_subparsers(dest="command", required=True)
    add = sub.add_parser("add", help="add a note")
    add.add_argument("title")
    add.add_argument("--body", default="")
    add.add_argument("--tag", action="append", default=[])
    ls = sub.add_parser("list", help="list notes")
    ls.add_argument("--tag", action="append", default=[])
    find = sub.add_parser("search", help="search notes")
    find.add_argument("query")
    for name in ("show", "delete"):
        cmd = sub.add_parser(name, help=f"{name} a note")
        cmd.add_argument("id", type=int)
    args = parser.parse_args(argv)

    path = args.file or Path(os.environ.get("NOTES_FILE", DEFAULT_PATH)).expanduser()
    store = JsonFileStore(path)
    try:
        if args.command == "add":
            note = store.add(args.title, args.body, args.tag)
            print(f"added #{note.id}")
        elif args.command in ("list", "search"):
            if args.command == "list":
                notes = store.list(tags=args.tag)
            else:
                notes = store.search(args.query)
            for n in notes:
                tags = f"  [{', '.join(n.tags)}]" if n.tags else ""
                print(f"#{n.id}  {n.title}{tags}")
        elif args.command == "show":
            n = store.get(args.id)
            print(f"#{n.id}  {n.title}\n{n.body}")
        elif args.command == "delete":
            store.delete(args.id)
            print(f"deleted #{args.id}")
    except NoteNotFound:
        print(f"note #{args.id} not found", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
