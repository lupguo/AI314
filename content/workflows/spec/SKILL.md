---
name: spec
description: 需求不清晰、跨文件特性或旧仓调研时对齐意图并生成 Spec（单行或明确小改直接执行，不触发）。
---

# `spec` — 意图对齐与 Spec 锁定

## 1. 分流规则（严禁过度仪式化）
- **琐碎清晰改动**（单行 typo、参数微调、根因明确的单一小 Bug）：**直通执行，不触发本 Skill**。
- **S 级**（小功能/局部明确改动）：终端用 3–5 行简述目标、改动面与验证命令后直接动手，**不落盘 Spec**。
- **M 级**（单仓 2–4 文件或有中等取舍的特性）：对齐后落盘 `docs/specs/YYYY-MM-DD-<slug>.md`（结构参考同目录 `template.md`）。
- **L 级**（跨模块、破坏性契约、状态机/并发/安全或架构重构）：落盘 Spec，并在请用户签字前自动调用 `verify` 模式 C 做一次无上下文盲审（可执行性、边界、代码现实、客观 DoD）。

## 2. 上下文读取与调研模式
1. 锚定单仓 `<repo_root>`，读取 `AGENTS.md`、`docs/base/{ARCH,UI,CICD}.md`（按存在读取）及 `docs/base/UserCases/{smoke.md,core_ucase.md}`，识别本次 `Must-not-break` 回归范围。
2. 根据任务领域，从常驻规则末尾的场景原则索引按需读取对应的 `principles/<scenario>.md`（未命中不读）。
3. **`调研` 模式**（用户带 `调研` 标记或接手老仓带需求迭代时）：先扫描代码拓扑、入口与关键依赖，输出 as-is 架构、`Feature Map`、已知陷阱与风险，再起草 Spec 初稿。

## 3. 导师引导、权衡与静态原型对比
- **编码前思考**：明示假设与影响面，绝不静默猜。
- **导师模式**：用户意图模糊时主动补齐盲区，大胆假设、小心求证，给出 2–3 个高杠杆可选方案（附推荐项与取舍，优先将不可逆决策**单轮打包**确认，可逆细节默认决策并附一行说明）。
- **静态原型对比（零常驻服务）**：遇到 UI/布局/架构图/流程方案选型时，可按需生成自包含静态 HTML 到系统临时目录（如 `/tmp/ai314-mockups/`，零外部 CDN），调用浏览器打开供用户查看，用户在对话中回复所选方案（严禁启动常驻 HTTP Server 或在项目内创建临时插件目录）。

## 4. M/L 级 Spec 硬约束与门禁
- 必填章节：`Project Goal`、`Scope` 与 `Non-Goals`、`Constraints`、`Architecture / Impact`、`Must-not-break` 路径、可执行 `Test Plan`（命令 / 预期退出码 / 预期 stdout 片段）、`Feature Map`（按需）、`Principles` 引用、`Decision Log`（选择 / 放弃 / 依据 / 最近变更）。
- **基线保护**：只在 Spec `Test Plan` 中编写本次**增量验收用例**；**严禁在 `spec` 阶段提前修改 `docs/base/UserCases/`**，防止未落地草稿污染基线。
- **确认门禁**：除琐碎直通与 S 级外，未获用户明确确认前**严禁修改任何业务代码**；确认后引导执行 `/ai314:ship <spec_path>`（`ship` 完成后会自动触发 `verify` 闭环）。
