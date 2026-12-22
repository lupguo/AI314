# iOS 客户端初始化蓝图

> 定位：供 `/ai314:init` 在 0→1 建项时参考并落盘到 `docs/ai314/base/`，日常开发以项目自身文档为准。

## 1. 默认技术栈
- **语言与并发**：Swift 6（Strict Concurrency）+ Swift Concurrency（`async/await`, `Actor`）
- **UI 与架构**：SwiftUI（iOS 17+ 优先 `@Observable`），架构采用 MVVM + Clean Service
- **网络与存储**：原生 `URLSession`（泛型 `APIClient` + `Codable`）；SwiftData 或 GRDB.swift；凭证存 Keychain
- **包管理**：纯 Swift Package Manager（SPM）

## 2. 推荐目录拓扑
```text
App/
├── Entry/           # @main 入口、生命周期、DeepLink 路由
├── Features/        # 按业务模块划分（View + ViewModel）
├── DesignSystem/    # Color / Typography / Spacing Token 与基础组件
├── Core/
│   ├── Network/     # APIClient、拦截器、统一错误映射
│   ├── Storage/     # SwiftData / Keychain / 本地缓存
│   └── Models/      # 共享实体与 DTO
└── Resources/       # Localizable.xcstrings、Assets.xcassets
```
- 依赖方向：`View` 不直接发请求或查库，经 `ViewModel` 调 `Core/`；`Core/` 不反向依赖 `Features/`。

## 3. 核心避坑清单
- **HIG 规范**：优先 `NavigationStack` + `TabView`，主按钮热区 ≥ `44×44pt`，适配安全区与键盘避让。
- **四态完备**：异步页面显式处理 `loading`、`loaded`、`empty`、`error`（带重试）。
- **内存与取消**：逃逸闭包注意 `[weak self]`；视图销毁时取消挂起的 `Task`。
- **权限合规**：访问敏感能力前在 `Info.plist` 写清用途并处理拒绝后的降级引导。

## 4. 默认自检命令
`xcodebuild test -scheme App -destination 'platform=iOS Simulator,name=iPhone 16' -quiet`
