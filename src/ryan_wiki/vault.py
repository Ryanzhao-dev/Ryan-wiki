"""知识库目录结构：raw/ 原件层 + wiki/ 成品层。"""

from __future__ import annotations

import hashlib
import re
import shutil
from pathlib import Path

WIKI_DIRS = ["concepts", "entities", "sources", "syntheses"]
WIKI_FILES = {
    "index.md": "# 索引\n\n",
    "log.md": "# 编译日志\n\n",
    "overview.md": "# 知识库总览\n\n",
}


def init_vault(root: Path) -> list[Path]:
    """创建知识库骨架，返回新建的路径（已存在的跳过）。"""
    created: list[Path] = []
    for rel in ["raw", "graph", "tools", *[f"wiki/{d}" for d in WIKI_DIRS]]:
        path = root / rel
        if not path.exists():
            path.mkdir(parents=True)
            created.append(path)
    for name, content in WIKI_FILES.items():
        path = root / "wiki" / name
        if not path.exists():
            path.write_text(content, encoding="utf-8")
            created.append(path)
    return created


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def ingest(root: Path, source: Path) -> Path | None:
    """把原件复制进 raw/；内容已存在（同哈希）时返回 None 表示跳过。"""
    raw = root / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    digest = _sha256(source)
    for existing in raw.iterdir():
        if existing.is_file() and _sha256(existing) == digest:
            return None
    dest = raw / source.name
    stem, suffix = source.stem, source.suffix
    counter = 1
    while dest.exists():
        dest = raw / f"{stem}-{counter}{suffix}"
        counter += 1
    shutil.copy2(source, dest)
    return dest


_WIKILINK = re.compile(r"\[\[([^\]|#]+)")


def lint(root: Path) -> list[str]:
    """检查 wiki/ 里的断链，返回问题列表（空列表表示健康）。"""
    wiki = root / "wiki"
    if not wiki.exists():
        return [f"wiki/ 不存在：{wiki}"]
    pages = {p.stem for p in wiki.rglob("*.md")}
    problems: list[str] = []
    for page in sorted(wiki.rglob("*.md")):
        text = page.read_text(encoding="utf-8", errors="ignore")
        for target in _WIKILINK.findall(text):
            if target.strip() not in pages:
                problems.append(f"{page.relative_to(root)}: 断链 [[{target.strip()}]]")
    return problems
