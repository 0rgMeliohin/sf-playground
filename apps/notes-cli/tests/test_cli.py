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


def _seed(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> list[str]:
    f = ["--file", str(tmp_path / "n.json")]
    main([*f, "add", "One", "--tag", "work", "--tag", "urgent"])
    main([*f, "add", "Two", "--tag", "work"])
    main([*f, "add", "Three", "--tag", "urgent"])
    capsys.readouterr()
    return f


def test_list_repeated_tags_require_all(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    f = _seed(tmp_path, capsys)
    assert main([*f, "list", "--tag", "work", "--tag", "urgent"]) == 0
    assert capsys.readouterr().out == "#1  One  [urgent, work]\n"


def test_list_single_tag(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    f = _seed(tmp_path, capsys)
    assert main([*f, "list", "--tag", "work"]) == 0
    assert capsys.readouterr().out == "#1  One  [urgent, work]\n#2  Two  [work]\n"


def test_list_no_tag(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    f = _seed(tmp_path, capsys)
    assert main([*f, "list"]) == 0
    assert capsys.readouterr().out.count("\n") == 3


def test_list_no_match(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    f = _seed(tmp_path, capsys)
    assert main([*f, "list", "--tag", "work", "--tag", "missing"]) == 0
    assert capsys.readouterr().out == ""


def test_list_duplicate_tags_case_insensitive(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    f = _seed(tmp_path, capsys)
    assert main([*f, "list", "--tag", "WORK", "--tag", "work", "--tag", "urgent"]) == 0
    assert capsys.readouterr().out == "#1  One  [urgent, work]\n"
