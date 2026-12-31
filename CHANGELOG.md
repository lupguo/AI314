# Changelog

## v0.6.4 - 2027-01-01

- 吸收降摩擦对齐与架构腐化体检准则，静态原型目录迁至 docs/drafts/

## v0.6.3 - 2026-12-31

- 升级原则模板并扩展至 7 条高密度场景原则

## v0.6.2 - 2026-12-31

- 宪法去黑话并融入Karpathy准则、重构spec/ship/verify分工、用例迁至docs/ucases并消除发版重复构建

## v0.6.1 - 2026-12-31

- 收敛 content/skills、升级 principle-* 场景原则技能规范并支持默认 patch 递增与一键安装

## v0.6.0 - 2026-12-23

- 多仓库场景下将 docs/ai314 与 lessons 锚定到目标 Git 仓库根；构建校验新增 L0/SKILL 行数与 token 预算守卫及 CLI 统计；将 L0 宪法、spec/debug 工作流与 8 个显式命令重构为英文极简 DSL 以降低 token 消耗，并同步精简 docs/ai314/base/ 导图文档

## v0.5.0 - 2026-12-22

- AI314 v2（Less Is More）架构升级：极薄 L0 底线 + spec/debug 工作流 + 8 显式命令（含 /ai314:stats）+ 5 套可扩展栈蓝图；默认方案 A 0-token 采集与 /ai314:retro 复盘；引入 docs/ai314/base/ 导图原则与 Git 增量探针、无上下文 Builder Check 盲审及 SPEC 终验自动本地 commit 闭环

## v0.4.0 - 2026-11-27

- 新增经验自动回流闭环（lessons loop）：Stop hook 0 token 捕获纠正/返工/测试先挂后过/命令连续失败/OK 信号，按阈值无头提炼为项目 docs/ai314/lessons.md 并汇总全局库，可选自动向 upstream 提 PR；Agent/模型/代理统一配置于 ~/.ai314/config.toml

## v0.3.0 - 2026-11-27

- 宪法精简为 14 条并对齐原稿意图；文档即契约改为 superpowers spec + docs/base 活文档；新增 ai314:docs-base-sync；planning/code-review/onboard 同步调整

## v0.2.0 - 2026-11-27

- 宪法第 7 条：超出复杂度上限时必须先拆分再继续添加功能

## v0.1.0 - 2026-11-27

- 首个插件化版本：内容 × 平台正交构建，支持 Claude Code 与 Antigravity。
