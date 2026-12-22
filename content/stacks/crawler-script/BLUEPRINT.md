# 爬虫与自动化采集脚本初始化蓝图

> 定位：供 `/ai314:init` 在 0→1 建项时参考并落盘到 `docs/ai314/base/`，日常开发以项目自身文档为准。

## 1. 默认技术栈
- **HTTP/API 采集（首选）**：Python 3.12+ + `httpx`（异步）+ `tenacity`（重试）+ `pydantic`（校验）
- **强 JS 渲染采集**：异步 `Playwright` + 持久化上下文
- **HTML 解析**：`selectolax` 或 `parsel`（避免正则硬解复杂 HTML）

## 2. 推荐目录拓扑
```text
├── config/          # 站点规则、请求头模板、速率配置（不含密钥）
├── core/
│   ├── client.py    # 限流（Semaphore）、代理注入与自动重试客户端
│   ├── parser.py    # 纯解析逻辑（HTML/JSON → Pydantic，零网络 I/O）
│   └── storage.py   # 幂等落盘适配器（SQLite / PostgreSQL / JSONL）
├── spiders/         # 站点采集编排
├── tests/fixtures/  # 真实响应样本，供离线单测解析器
└── run.py           # CLI 入口（支持 --limit / --resume / --dry-run）
```
- 依赖方向：`core/parser.py` 保持纯函数，不发起网络请求。

## 3. 核心避坑清单
- **超时与限流**：显式设置 connect/read 超时，用 `asyncio.Semaphore` 限并发并加随机抖动延迟。
- **幂等与续传**：以业务指纹做主键并采用 `UPSERT`，支持中断后无缝恢复。
- **离线调试**：先存 1 份真实响应到 `tests/fixtures/` 跑通单测，再连网全量运行。
- **异常隔离与凭证**：单页失败或 403/429 记入死信日志 `logs/failed_tasks.jsonl` 不中断全局；代理、Cookie、Token 从 `.env` 读取。

## 4. 默认自检命令
`pytest tests/ && python run.py --dry-run --limit=5`
