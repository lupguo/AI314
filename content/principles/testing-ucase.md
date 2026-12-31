---
scenario: testing-ucase
triggers: 编写 Spec Test Plan、维护 docs/base/UserCases/ 冒烟与核心用例、设计验收命令或补充测试时
---

# 测试与 UserCases 原则

## 权衡红线（Prefer X over Y）
- Prefer **可执行验收命令（命令 + 预期退出码 + 预期 stdout/状态片段）** over 不可证伪的“功能正常”“人工看一下”。
- Prefer **`smoke.md`（小而快、`ship` 必跑黄金路径）与 `core_ucase.md`（按模块沉淀的核心特性用例）分级维护** over 把所有用例堆成一份无人执行的巨型文档。
- Prefer **Spec `Test Plan` 先承载增量用例，经 `ship` 自动 `verify` 实证通过后再沉淀进 `docs/base/UserCases/`** over 在 `spec` 草稿阶段直接改基线用例。
- Prefer **测试诚实（测真实行为、保留失败现场、用独立输入验证）** over 弱化断言、`skip` 测试、mock 掉被测核心或复用改代码前的旧输出。

## 可执行检查
- 每条验收项均能直接执行并产生明确退出码与输出片段；断言在改动后真实运行取得。
- 改动完成后核对：本次受影响的 `docs/base/UserCases/smoke.md` 与对应 `core_ucase.md` 均通过；新增稳定核心用例已回写至对应文件。

## 元数据
- 创建日期：2026-12-31
- 来源场景：Spec 与基线用例漂移、伪造验证证据及回归用例无人维护问题
- 最近改变决策日期：2026-12-31
