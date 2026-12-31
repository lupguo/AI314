# macOS MenuBar App 初始化蓝图

> 定位：供 `/ai314:init` 在 0→1 建项时参考并落盘到 `docs/ai314/base/`，日常开发以项目自身文档为准。

## 1. 默认技术栈
- **语言与并发**：Swift 6（Strict Concurrency，`@MainActor` 隔离 UI）
- **UI 框架**：SwiftUI（`MenuBarExtra(.window)` + `Settings` Scene），底层按需桥接 AppKit
- **存储与分发**：`@AppStorage` / `UserDefaults` + SwiftData/GRDB + Keychain；可选 `KeyboardShortcuts`、`Sparkle`

## 2. 推荐目录拓扑
```text
Sources/
├── App/             # @main 入口、AppDelegate、MenuBarExtra / Settings 注册
├── Features/        # Popover 主面板与设置页 View + ViewModel
├── Core/
│   ├── Services/    # 系统能力封装（剪贴板/热键/权限/代理）
│   └── Models/      # 数据模型与持久化 Schema
└── Resources/       # Assets.xcassets（菜单栏图标用单色 Template Image）
```
- 依赖方向：`Core/Services/` 不 import SwiftUI，通过 `AsyncStream` 或 `@Observable` 发布状态。

## 3. 核心避坑清单
- **常驻策略**：默认 `LSUIElement = YES`（无 Dock 图标），必须提供显式“退出应用 (`Cmd+Q`)”按钮。
- **Popover 尺寸**：宽度建议 `320px ~ 420px`、高度 ≤ `560px`，动态列表包在 `ScrollView` 内防止撑爆边界。
- **原型预览**：界面布局调整可复用同目录 `preview_template.html` 在 `docs/_drafts/` 预览多宽度效果。
- **权限与主线程**：系统权限提供状态检测与跳转 `System Settings`；子进程、网络、文件 I/O 放后台 `Task`，不阻塞 `@MainActor`。

## 4. 默认自检命令
`swift build && swift test`
