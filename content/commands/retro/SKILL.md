---
name: retro
description: 仅当用户显式调用 /ai314:retro 时使用：基于近期会话捕获的纠偏与 OK 信号进行强模型复盘，沉淀避坑经验与默认放行决策以减少人工干预。
---

# AI314 反馈复盘与减少人工干预（方案 A）

仅在用户显式调用 `/ai314:retro` 时执行。在当前强模型会话中直接复盘，不依赖外部 LLM API。

## 1. 拉取待复盘信号

1. 定位插件内的 `ai314-lessons` 脚本（通常位于 `~/.gemini/config/plugins/ai314/hooks/ai314-lessons` 或当前插件 `hooks/ai314-lessons`），先按 L0 §0 锁定 `<repo_root>`；若当前处于多仓父目录且目标仓不明确，先运行 `ai314-lessons status` 列出各子仓及待复盘信号数与用户确认后再执行：
   ```sh
   ai314-lessons digest --project "<repo_root>"
   ```
   若找不到脚本，直接读取 `<repo_root>/.ai314/inbox.jsonl` 与 `<repo_root>/.ai314/state.json`。
2. 读取本项目现有 `<repo_root>/docs/ai314/lessons.md`（若存在），避免重复建议。
3. 若 inbox 为空，直接告知用户“暂无待复盘信号”并结束；若用户想回顾特定历史会话，可按需读取 `state.json` 中指向的 transcript 补充上下文。
   - 如需观察长期效果，可运行 `/ai314:stats`（底层对应 `ai314-lessons stats --project "<repo_root>"`）查看各周纠偏率、无效 OK 率与返工率趋势。

## 2. 聚焦分析与严格分类

把发现精炼为具体、可执行的条目（**宁缺毋滥，丢弃一次性偶然噪声**），严格分为三类：

1. **本项目经验 → `docs/ai314/lessons.md`**
   - **反面经验**（源于 `correction` / `rework` / `test_flip` / `tool_fail`）：场景 + 症状 + 一句可执行正确做法。
   - **可默认放行的提问**（源于高频 `ok`）：哪类提问你总是直接放行 → 改为默认采用 X，后续不再打断。
2. **AI314 命令 / 栈蓝图改进建议**（跨项目可复用，属于流程或特定技术栈）
   - 指明具体目标文件（如 `content/workflows/spec/SKILL.md`、`content/commands/docs/SKILL.md` 或 `content/stacks/<name>/BLUEPRINT.md`）与最小修改文案。
3. **L0 宪法候选**（极高门槛！）
   - 仅当某个原则跨多个项目、多种技术栈反复出现，且能压缩合并进现有 L0 条款而不让 L0 膨胀时才提出；默认标为“谨慎评估”。

## 3. 逐条确认与落盘清理

1. 向用户呈报分类建议表（每条附信号次数/证据摘要与拟写入目标），**等待用户逐条确认**（同意 / 修改 / 驳回）。
2. 对已同意的：
   - 本项目条目写入或合并进 `<repo_root>/docs/ai314/lessons.md`（保持 ≤150 行，过旧低频条目可移入 `lessons-archive.md`）。
   - AI314 仓库改进建议：仅在用户明确要求时修改对应文件或给出 patch，不擅自改动全局规范。
3. 完成后执行清理，避免下次重复复盘：
   ```sh
   ai314-lessons clear --project "<repo_root>" --count <本次已复盘的shown条数>
   ```
   汇报本次沉淀条目数、默认放行新增数与已清理信号数。
