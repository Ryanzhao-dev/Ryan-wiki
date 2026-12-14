"""ryan-wiki 命令行入口。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .vault import ingest, init_vault, lint


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="ryan-wiki", description="LLM Wiki 合成软件")
    parser.add_argument("--version", action="version", version=f"ryan-wiki {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="创建知识库骨架（raw/ + wiki/）")
    p_init.add_argument("path", nargs="?", default=".", help="知识库目录，默认当前目录")

    p_ingest = sub.add_parser("ingest", help="把原件复制进 raw/（按内容哈希去重）")
    p_ingest.add_argument("files", nargs="+", help="要入库的文件")
    p_ingest.add_argument("--vault", default=".", help="知识库目录，默认当前目录")

    p_compile = sub.add_parser("compile", help="把 raw/ 原件编译成 wiki/ 页面（v0.2）")
    p_compile.add_argument("--vault", default=".", help="知识库目录，默认当前目录")

    p_lint = sub.add_parser("lint", help="检查 wiki/ 断链等健康问题")
    p_lint.add_argument("--vault", default=".", help="知识库目录，默认当前目录")

    p_query = sub.add_parser("query", help="基于 wiki/ 问答，回答带溯源（v0.4）")
    p_query.add_argument("question", help="问题")
    p_query.add_argument("--vault", default=".", help="知识库目录，默认当前目录")

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.command == "init":
        root = Path(args.path)
        created = init_vault(root)
        if created:
            print(f"已创建 {len(created)} 项：")
            for path in created:
                print(f"  {path}")
        else:
            print("骨架已存在，无需创建。")
        return 0

    if args.command == "ingest":
        root = Path(args.vault)
        for name in args.files:
            source = Path(name)
            if not source.is_file():
                print(f"跳过（不存在）：{name}", file=sys.stderr)
                continue
            dest = ingest(root, source)
            print(f"已入库：{dest}" if dest else f"已存在相同内容，跳过：{name}")
        return 0

    if args.command == "lint":
        problems = lint(Path(args.vault))
        if problems:
            print("\n".join(problems))
            return 1
        print("健康：未发现断链。")
        return 0

    if args.command in {"compile", "query"}:
        print(f"`{args.command}` 还在路线图上，尚未实现。")
        return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
