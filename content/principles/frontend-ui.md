---
scenario: frontend-ui
triggers: 涉及 Web/桌面/移动端 UI 界面、布局、Design Token、交互状态或视觉改版时
---

# 前端与 UI 原则

## 权衡红线（Prefer X over Y）
- Prefer **复用项目 `docs/base/UI.md` 的 Design Token 与既有组件** over 随手硬编码色值、字号、间距或另造平行组件（仅在确认引入新视觉体系时例外）。
- Prefer **清晰的信息层级与完整交互状态（loading / empty / error / success）** over 只画理想静态态。
- Prefer **真实浏览器/渲染环境实查证据** over 仅靠单测或构建通过就交付 UI 改动。
- Prefer **系统/组件库标准图标与轻量自包含交互** over 手绘粗糙 SVG 或为简单切换引入重型依赖。

## 可执行检查
- 构建/类型检查退出码为 `0`（具体命令以 `docs/base/CICD.md` 为准）。
- 启动真实服务后用浏览器/Playwright/Orca browser 打开目标页面：断言 `0 console error`、`0 异常 5xx`、关键交互链路可用并保留断言或截图证据。
- 若存在 `docs/base/UI.md`，逐项核对核心 Token、密度与关键响应式断点无明显回归。

## 元数据
- 创建日期：2026-12-31
- 来源场景：Web/Admin 与客户端 UI 迭代高频视觉回归及缺少真实渲染证据问题
- 最近改变决策日期：2026-12-31
