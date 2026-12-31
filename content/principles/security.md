---
scenario: security
triggers: 涉及认证鉴权、权限边界、密钥凭证、测试账号记录、SQL/Shell/HTML 拼接或敏感日志时
---

# 安全原则

## 权衡红线（Prefer X over Y）
- Prefer **环境变量与 gitignored 的 `.env*` 管理密钥** over 硬编码凭证或在聊天/文档/代码中落盘真实密钥。
- Prefer **`docs/base/CICD.md` 仅记录测试环境地址、非敏感账号名、登录方式及密码/Token 对应的环境变量名** over 写入明文密码、真实生产账号或 API Token。
- Prefer **服务端入口鉴权 + 最小权限 + 参数化查询/结构化参数数组** over 依赖前端隐藏入口、字符串拼接 SQL/Shell 或未转义 HTML 注入。
- Prefer **脱敏日志与拒绝泄露内部堆栈/秘密** over 原样打印请求头、Cookie、Token 或完整连接串。

## 可执行检查
- 扫描本次 Diff 与新增文档（含 `docs/base/CICD.md`、`docs/specs/`、`docs/plans/`）无疑似 API Key、Token、私钥、明文密码或未忽略的 `.env*` 文件。
- 越权/未登录访问测试：关键受保护接口在无凭证或跨租户条件下返回预期 `401`/`403`。
- 含外部输入的 SQL/命令/模板渲染路径通过参数化或转义单测。

## 元数据
- 创建日期：2026-12-31
- 来源场景：密钥泄漏防护、`CICD.md` 测试账号规范、鉴权绕过与注入高危底线
- 最近改变决策日期：2026-12-31
