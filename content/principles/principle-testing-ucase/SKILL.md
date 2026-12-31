---
name: principle-testing-ucase
description: 编写 Spec Test Plan、维护 docs/ucases/ 冒烟与核心用例、设计分级验收命令或补充测试时应用。
---

# 测试与用例分层原则

## 权衡红线（Prefer X over Y）
- Prefer **可执行验收命令（命令 + 预期退出码 + 预期 stdout/状态片段）** over 不可证伪的“功能正常”“人工看一下”。
- Prefer **快慢分层（`docs/ucases/smoke_uc.md` 保持 ≤30s 秒级快冒烟，重型慢测/Eval 放 `docs/ucases/core_uc.md` 按变更域精准触发）** over 把慢测塞进冒烟或无差别全量重跑。
- Prefer **Spec `Test Plan` 先承载增量用例，经 `verify` 实证通过后再沉淀进 `docs/ucases/`** over 在 `spec` 草稿阶段直接改基线用例。
- Prefer **测试诚实（测真实行为、保留失败现场、用独立输入验证）** over 弱化断言、`skip` 测试、mock 掉被测核心或复用改代码前的旧输出。

## 可执行检查
- 每条验收项均能直接执行并产生明确退出码与输出片段；断言在改动后真实运行取得。
- 改动完成后核对：本次受影响的 `docs/ucases/smoke_uc.md` 与命中变更域的 `docs/ucases/core_uc.md` 均通过；新增稳定核心用例已回写至对应文件。

## 元数据
- 来源场景：Spec 与基线用例漂移、重型回归误入冒烟导致小改耗时过长及伪造验证证据问题
