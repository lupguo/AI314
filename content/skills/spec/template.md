# [项目/功能名] Spec

- **日期**：`YYYY-MM-DD`
- **级别**：`M | L`
- **状态**：`草稿（待确认） | 已确认 | 已实施`

## 1. Project Goal
一句话说明：解决什么问题、给谁用、成功长什么样。

## 2. Scope & Non-Goals
- **In Scope**：
- **Non-Goals（明确不做）**：

## 3. Tech Stack & Constraints
- **必须使用**：
- **绝对禁止**：
- **决策边界（Agent 可默认决策并写入 Decision Log）**：

## 4. Architecture & Impact
目录分层、模块变更、数据流、关键接口与边界校验点（可用 Mermaid/表格）。

## 5. Must-not-break 路径
列出受本次改动影响的 `docs/base/UserCases/smoke.md` 或 `core_ucase.md` 既有黄金路径。

## 6. Test Plan（增量验收用例，必须可执行）
> 仅记录本次新增/变更验收项；**`ship` 自动 `verify` 通过后再沉淀进 `docs/base/UserCases/`**。

| 验收项 | 命令 | 预期退出码 | 预期 stdout/状态片段 |
| :-- | :-- | :-- | :-- |
| 示例 | `<可执行命令>` | `0` | `<关键字>` |

## 7. Feature Map（按需，无则省略）
| 功能 | 触发路径 | 控制方式 | 已知陷阱 |
| :-- | :-- | :-- | :-- |

## 8. Principles（按需，无则省略）
仅列出本次真正改变了方案权衡的 `AGENTS.md` 或 `principle-<name>/SKILL.md` 红线。

## 9. Decision Log（对齐与执行中追加）
| 决策 | 选择 | 放弃 | 依据/原则 | 失败根因（M 级执行回写，可选） |
| :-- | :-- | :-- | :-- | :-- |
