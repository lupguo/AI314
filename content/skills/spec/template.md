# [项目/功能名] Spec

> 只写目标、范围、外部契约、权衡与行为级验收，禁写逐文件改动明细、内部签名与伪代码；M 级尽量 1 屏可读。

- **日期**：`YYYY-MM-DD`
- **级别**：`M | L`
- **状态**：`草稿（待确认） | 已确认 | 已实施`

## 1. Project Goal
一句话说明：解决什么问题、给谁用、成功长什么样。

## 2. Scope & Non-Goals
- **In Scope**：
- **Non-Goals（明确不做）**：

## 3. Constraints
- **硬约束与对外契约**（公开 API / CLI / Schema 变更、技术红线）：
- **决策边界**（执行阶段可自行决定的实现细节）：

## 4. Module Impact
| 模块 | 职责变化 |
| :-- | :-- |
| `<module>` | `<职责变化一句话，禁写逐文件实现细节>` |

## 5. Must-not-break 路径
列出受本次改动影响的 `docs/ucases/smoke_uc.md` 或 `docs/ucases/core_uc.md` 既有黄金路径。

## 6. Test Plan（行为级增量验收）
> 仅记录本次新增/变更验收项；**经 `verify` 实证通过后再沉淀进 `docs/ucases/`**。

| 验收项 | 验证命令 | 预期结果 |
| :-- | :-- | :-- |
| 示例 | `<可执行命令>` | 退出码 `0`；`<关键状态/输出>` |

## 7. Feature Map & Principles（按需，无则省略）
- **Feature Map**：功能 / 触发路径 / 控制方式 / 已知陷阱。
- **Principles**：仅列出真正改变了方案权衡的 `AGENTS.md` 或 `principle-<name>/SKILL.md` 条款。

## 8. Decision Log
| 决策 | 选择 | 放弃 | 依据 |
| :-- | :-- | :-- | :-- |
