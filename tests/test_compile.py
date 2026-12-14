from pathlib import Path
from ryan_wiki.compile import compile_vault
from ryan_wiki.vault import init_vault, ingest

def _vault_with_note(tmp_path: Path) -> Path:
    init_vault(tmp_path)
    src = tmp_path / "note.md"
    src.write_text("# 软路由\n\nN100 功耗低，适合做 [[OpenWrt]] 软路由。", encoding="utf-8")
    ingest(tmp_path, src)
    return tmp_path

def test_compile_mock_writes_page_with_provenance(tmp_path):
    root = _vault_with_note(tmp_path)
    results = compile_vault(root, provider="mock")
    assert len(results) == 1 and results[0].page is not None
    text = results[0].page.read_text(encoding="utf-8")
    assert "source: raw/note.md" in text and "source_sha256:" in text
    assert "[[note]]" in (root / "wiki" / "index.md").read_text(encoding="utf-8")

def test_compile_is_incremental(tmp_path):
    root = _vault_with_note(tmp_path)
    compile_vault(root, provider="mock")
    again = compile_vault(root, provider="mock")
    assert again[0].page is None  # 哈希没变，跳过
    forced = compile_vault(root, provider="mock", force=True)
    assert forced[0].page is not None

def test_compile_uses_injected_chat(tmp_path):
    root = _vault_with_note(tmp_path)
    seen = {}
    def fake(prompt):
        seen["prompt"] = prompt
        return "# 软路由\n\n## 摘要\n\nN100 适合软路由。\n"
    results = compile_vault(root, provider="ollama", chat_fn=fake)
    assert "N100" in seen["prompt"]
    assert "model: qwen2.5:3b" in results[0].page.read_text(encoding="utf-8")
