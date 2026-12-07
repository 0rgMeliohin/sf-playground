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


def test_edit_note(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    f = ["--file", str(tmp_path / "n.json")]
    main([*f, "add", "Old", "--body", "text", "--tag", "work"])
    capsys.readouterr()
    assert main([*f, "edit", "1", "--title", "New", "--tag", "a", "--tag", "b"]) == 0
    assert capsys.readouterr().out == "updated #1\n"
    main([*f, "show", "1"])
    assert capsys.readouterr().out == "#1  New\ntext\n"
    main([*f, "list"])
    assert capsys.readouterr().out == "#1  New  [a, b]\n"


def test_edit_body_only(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    f = ["--file", str(tmp_path / "n.json")]
    main([*f, "add", "Old", "--tag", "work"])
    capsys.readouterr()
    assert main([*f, "edit", "1", "--body", "new body"]) == 0
    capsys.readouterr()
    main([*f, "show", "1"])
    assert capsys.readouterr().out == "#1  Old\nnew body\n"
    main([*f, "list"])
    assert capsys.readouterr().out == "#1  Old  [work]\n"


def test_edit_unknown(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    f = ["--file", str(tmp_path / "n.json")]
    assert main([*f, "edit", "5", "--title", "x"]) == 1
    cap = capsys.readouterr()
    assert cap.err == "note #5 not found\n"
    assert cap.out == ""


def test_edit_empty_title(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    f = ["--file", str(tmp_path / "n.json")]
    main([*f, "add", "Old"])
    capsys.readouterr()
    assert main([*f, "edit", "1", "--title", "  "]) == 1
    assert capsys.readouterr().err == "title must not be empty\n"
    main([*f, "list"])
    assert capsys.readouterr().out == "#1  Old\n"


def test_edit_requires_change(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    f = ["--file", str(tmp_path / "n.json")]
    main([*f, "add", "Old"])
    capsys.readouterr()
    with pytest.raises(SystemExit) as exc:
        main([*f, "edit", "1"])
    assert exc.value.code == 2
    assert "give at least one of --title, --body, --tag" in capsys.readouterr().err
    main([*f, "list"])
    assert capsys.readouterr().out == "#1  Old\n"
