# Web Admin 后台初始化蓝图

> 定位：供 `/ai314:init` 在 0→1 建项时参考并落盘到 `docs/ai314/base/`，日常开发以项目自身文档为准。

## 1. 默认技术栈
- **核心框架**：React 19 + TypeScript（`strict: true`）+ Vite
- **UI 与样式**：Tailwind CSS + Shadcn/UI（或项目既定 Ant Design 5），使用语义化 Design Token
- **状态与表单**：TanStack Query（服务端状态）+ Zustand（轻量全局状态）+ React Hook Form + Zod

## 2. 推荐目录拓扑
```text
src/
├── api/             # 按域划分的请求函数与 Zod Schema（不混入 UI）
├── components/
│   ├── ui/          # 原子基础组件
│   └── business/    # 跨页面复用业务组件
├── hooks/           # 通用自定义 Hooks
├── layouts/         # 后台壳布局（侧栏/面包屑/标签）
├── pages/           # 路由页面（按模块拆 index.tsx + components/）
└── stores/          # Zustand 状态切片
```
- 依赖方向：`src/api/` 不引用 React 组件或 UI 状态；跨 ≥2 模块复用再提升至 `components/business/`。

## 3. 核心避坑清单
- **语义化 Token**：禁止散落硬编码色值，统一走主题变量 / Design Token。
- **标准 CRUD 布局**：列表页推荐“单行筛选栏 + 右侧主按钮 + 服务端分页表格 + Drawer/Dialog 表单”，避免无必要的深层路由跳转丢失筛选上下文。
- **危险操作与 URL 状态**：删除/重置/批量操作加二次确认（`AlertDialog`）；筛选关键词、Tab、页码同步到 URL Query Params。
- **避免手写 fetch**：服务端数据请求与缓存走 TanStack Query，避免在 `useEffect` 手拼 loading/error。

## 4. 默认自检命令
`npm run typecheck && npm run lint && npm run build`
