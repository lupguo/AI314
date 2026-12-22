# Go 微服务初始化蓝图

> 定位：供 `/ai314:init` 在 0→1 建项时参考并落盘到 `docs/ai314/base/`，日常开发以项目自身文档为准。

## 1. 默认技术栈
- **语言与框架**：Go 1.23+，Kratos 或 Gin + gRPC（`google.golang.org/grpc`）
- **存储与缓存**：PostgreSQL + GORM（或 sqlc）；Redis（`github.com/redis/go-redis/v9`）
- **契约与校验**：Protobuf v3（`buf` / `protoc`）+ `protovalidate` 或 `go-playground/validator`
- **基础设施**：`uber-go/zap` + OpenTelemetry + `spf13/viper` + Wire 依赖注入

## 2. 推荐目录拓扑
```text
├── api/<service>/v1/    # .proto 接口契约与生成的 pb.go（唯一真相源）
├── cmd/<service>/       # 入口、依赖装配与 Graceful Shutdown
├── internal/
│   ├── service/         # RPC/HTTP 接入层：DTO 转换与参数校验
│   ├── biz/             # 领域层：UseCase 与 Repo 接口（零基础设施依赖）
│   ├── data/            # 数据仓储层：实现 biz 接口，操作 DB/Redis/MQ
│   └── server/          # Server 初始化与中间件
├── migrations/          # 版本化增量 SQL 迁移（up/down）
└── Makefile             # 可复用同目录 Makefile.tpl
```
- 依赖方向：`service -> biz <- data`，`internal/biz/` 不 import ORM/Redis/Web 框架。

## 3. 核心避坑清单
- **契约先行**：先改 `api/**/*.proto` 并重新生成代码，不手改 `.pb.go`。
- **Context 与超时**：涉及 I/O 的函数首参透传 `ctx context.Context` 并设置显式超时。
- **迁移安全**：生产代码不使用 `AutoMigrate`，统一走 `migrations/` 版本化脚本。
- **错误与并发**：底层错误在 `data` 层拦截转换；并发扇出优先 `errgroup.WithContext`，测试默认带 `-race`。

## 4. 默认自检命令
`golangci-lint run ./... && go test -race -cover ./... && go build ./cmd/...`
