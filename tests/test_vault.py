from pathlib import Path

from ryan_wiki.vault import ingest, init_vault, lint


def test_init_vault_creates_structure(tmp_path: Path) -> None:
    created = init_vault(tmp_path)
    assert created
    assert (tmp_path / "raw").is_dir()
    assert (tmp_path / "wiki" / "concepts").is_dir()
    assert (tmp_path / "wiki" / "index.md").is_file()
    # 再次 init 不重复创建
    assert init_vault(tmp_path) == []


def test_ingest_dedupes_by_content(tmp_path: Path) -> None:
    init_vault(tmp_path)
    source = tmp_path / "note.md"
    source.write_text("hello", encoding="utf-8")
    assert ingest(tmp_path, source) is not None
    assert ingest(tmp_path, source) is None


def test_lint_finds_broken_wikilink(tmp_path: Path) -> None:
    init_vault(tmp_path)
    (tmp_path / "wiki" / "concepts" / "a.md").write_text("见 [[不存在的页]]", encoding="utf-8")
    problems = lint(tmp_path)
    assert len(problems) == 1
    assert "不存在的页" in problems[0]
