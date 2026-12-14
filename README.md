# Ryan-wiki

LLM Wiki 合成软件 — 把原始资料编译成结构化的个人知识库。

> 状态：规划中，尚未发布可用版本。

## 它解决什么问题

笔记越攒越多，但原始资料（文章、剪藏、聊天记录、会议纪要）本身不是知识。
Ryan-wiki 用大模型把原始资料「编译」成互相链接的 Wiki 页面：
概念、实体、来源摘要与综合分析，并持续维护索引、日志与健康检查。

## 设计原则

- **原件不可变**：`raw/` 只进不出，任何结论都能溯源到原件。
- **成品可重建**：`wiki/` 是编译产物，删掉可以从 `raw/` 重新合成。
- **纯 Markdown**：不绑数据库，Obsidian 等工具可直接打开，git 做版本控制。
- **模型可换**：支持 OpenRouter 等云端模型，也支持 Ollama 本地模型。
- **增量编译**：只处理新增/变更的原件，不全量重跑。

## 计划结构

```
raw/            原始资料（不可变）
wiki/
  index.md      总索引
  log.md        编译日志
  overview.md   知识库总览
  concepts/     概念页
  entities/     实体页
  sources/      来源摘要页
  syntheses/    综合分析页
graph/          知识图谱数据
tools/          health / lint / build_graph
```

## 路线图

- [ ] v0.1：`ingest` — 原件入库与去重
- [ ] v0.2：`compile` — 原件 → Wiki 页面（概念/实体/来源）
- [ ] v0.3：`lint` / `health` — 断链、孤儿页、过期结论检查
- [ ] v0.4：`query` — 基于 Wiki 的问答，回答带溯源链接
- [ ] v0.5：图谱导出与 Obsidian 集成

## 快速开始

```bash
pip install -e .
ryan-wiki init my-vault        # 创建 raw/ + wiki/ 骨架
ryan-wiki ingest 文章.md --vault my-vault   # 原件入库（哈希去重）
ryan-wiki lint --vault my-vault             # 检查断链
```

架构草案见 [docs/architecture.md](docs/architecture.md)。

## 许可证

[MIT](LICENSE)
