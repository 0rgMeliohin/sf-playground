from pathlib import Path

import pytest
from notes_cli.main import main


def test_add_list_show_delete(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    f = ["--file", str(tmp_path / "n.json")]
    assert main([*f, "add", "Groceries", "--body", "milk", "--tag", "home"]) == 0
    assert main([*f, "add", "Standup", "--tag", "work"]) == 0
    capsys.readouterr()

    main([*f, "list", "--tag", "work"])
    assert capsys.readouterr().out == "#2  Standup  [work]\n"
    main([*f, "search", "milk"])
    assert "#1  Groceries" in capsys.readouterr().out
    main([*f, "show", "1"])
    assert capsys.readouterr().out == "#1  Groceries\nmilk\n"

    assert main([*f, "delete", "1"]) == 0
    assert main([*f, "show", "1"]) == 1
