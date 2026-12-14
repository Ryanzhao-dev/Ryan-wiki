"""compile: 把 raw/ 原件编译成 wiki/sources/ 页面。

设计要点（v0.2 原型）：
- 模型可换且不用二选一：OpenRouter 与 Ollama 都走 OpenAI 兼容的
  /chat/completions 接口，差别只有 base_url / model / 是否要 key。
  用 --provider openrouter|ollama 切换，--provider mock 可离线试跑。
- 增量：原件 sha256 记在 .ryan-wiki/state.json，没变过的跳过；
  --force 全部重编。
- 溯源：每页 frontmatter 带 source / source_sha256 / model / compiled_at。
- 零依赖：只用标准库 urllib，密钥只从环境变量读，不进仓库。
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

PROVIDERS = {
    # provider: (默认 base_url, 默认 model, 密钥环境变量或 None)
    "openrouter": ("https://openrouter.ai/api/v1", "openrouter/free", "OPENROUTER_API_KEY"),
    "ollama": ("http://localhost:11434/v1", "qwen2.5:3b", None),
    "mock": ("", "mock", None),
}

PROMPT = """你是个人知识库的编译器。把下面这篇原始资料编译成一页 Markdown：
1. 第一行用 # 写标题；
2. 然后「## 摘要」用 3-5 句概括；
3. 然后「## 要点」用无序列表列关键事实；
4. 涉及的人物、概念用 [[wikilink]] 标注，方便以后建页；
5. 只依据原文，不要编造原文没有的信息。

原文如下：
---
{content}
---
"""


@dataclass
class CompileResult:
    source: Path
    page: Path | None  # None = 跳过（未变化）
    reason: str = ""


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _slug(name: str) -> str:
    slug = re.sub(r"[^\w\-]+", "-", Path(name).stem, flags=re.UNICODE).strip("-")
    return slug or "untitled"


def _chat(base_url: str, model: str, api_key: str | None, prompt: str) -> str:
    body = json.dumps(
        {"model": model, "messages": [{"role": "user", "content": prompt}]}
    ).encode("utf-8")
    req = urllib.request.Request(
        f"{base_url.rstrip('/')}/chat/completions",
        data=body,
        headers={
            "Content-Type": "application/json",
            **({"Authorization": f"Bearer {api_key}"} if api_key else {}),
        },
    )
    with urllib.request.urlopen(req, timeout=300) as resp:
        data = json.load(resp)
    return data["choices"][0]["message"]["content"]


def _mock_compile(content: str) -> str:
    title = next(
        (ln.lstrip("# ").strip() for ln in content.splitlines() if ln.strip()),
        "未命名",
    )
    first = " ".join(content.split())[:200]
    return f"# {title}\n\n## 摘要\n\n{first}\n\n## 要点\n\n- （mock 模式占位，接入真实模型后生成）\n"


def compile_vault(
    root: Path,
    provider: str = "openrouter",
    model: str | None = None,
    base_url: str | None = None,
    force: bool = False,
    limit: int | None = None,
    chat_fn=None,  # 测试注入
) -> list[CompileResult]:
    if provider not in PROVIDERS:
        raise ValueError(f"未知 provider：{provider}（可选 {', '.join(PROVIDERS)}）")
    default_base, default_model, key_env = PROVIDERS[provider]
    base_url = base_url or os.environ.get("RYAN_WIKI_BASE_URL") or default_base
    model = model or os.environ.get("RYAN_WIKI_MODEL") or default_model
    api_key = os.environ.get(key_env) if key_env else None
    if provider != "mock" and key_env and not api_key and chat_fn is None:
        raise RuntimeError(f"缺少环境变量 {key_env}（密钥不要写进仓库）")

    raw = root / "raw"
    sources_dir = root / "wiki" / "sources"
    sources_dir.mkdir(parents=True, exist_ok=True)
    state_path = root / ".ryan-wiki" / "state.json"
    state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists() else {}

    results: list[CompileResult] = []
    todo = sorted(p for p in raw.iterdir() if p.is_file()) if raw.exists() else []
    if limit:
        todo = todo[:limit]

    for source in todo:
        digest = _sha256(source)
        if not force and state.get(source.name, {}).get("sha256") == digest:
            results.append(CompileResult(source, None, "未变化，跳过"))
            continue
        content = source.read_text(encoding="utf-8", errors="ignore")
        if chat_fn is not None:
            body = chat_fn(PROMPT.format(content=content))
        elif provider == "mock":
            body = _mock_compile(content)
        else:
            body = _chat(base_url, model, api_key, PROMPT.format(content=content))

        page = sources_dir / f"{_slug(source.name)}.md"
        now = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
        page.write_text(
            "---\n"
            f"source: raw/{source.name}\n"
            f"source_sha256: {digest}\n"
            f"provider: {provider}\n"
            f"model: {model}\n"
            f"compiled_at: {now}\n"
            "---\n\n" + body.strip() + "\n",
            encoding="utf-8",
        )
        state[source.name] = {"sha256": digest, "page": f"wiki/sources/{page.name}"}
        results.append(CompileResult(source, page))

    if any(r.page for r in results):
        state_path.parent.mkdir(parents=True, exist_ok=True)
        state_path.write_text(
            json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        _update_index_and_log(root, results, provider, model)
    return results


def _update_index_and_log(root: Path, results, provider: str, model: str) -> None:
    index = root / "wiki" / "index.md"
    existing = index.read_text(encoding="utf-8") if index.exists() else "# 索引\n\n"
    for r in results:
        if r.page and f"[[{r.page.stem}]]" not in existing:
            existing += f"- [[{r.page.stem}]]（来源：raw/{r.source.name}）\n"
    index.write_text(existing, encoding="utf-8")

    log = root / "wiki" / "log.md"
    stamp = datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M")
    done = [r for r in results if r.page]
    entry = f"- {stamp} compile（{provider}/{model}）：{len(done)} 页" + (
        "：" + "、".join(r.page.stem for r in done) if done else ""
    ) + "\n"
    log.write_text(
        (log.read_text(encoding="utf-8") if log.exists() else "# 编译日志\n\n") + entry,
        encoding="utf-8",
    )
