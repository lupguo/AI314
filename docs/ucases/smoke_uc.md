# AI314 快速冒烟用例（`smoke_uc.md`）

每次改动收口或发布前必跑的快速黄金路径（硬目标 ≤30s，不放重型行为 Eval）：

| 用例 ID | 场景 | 执行命令 | 预期结果 |
| :-- | :-- | :-- | :-- |
| SM-01 | 内容结构、frontmatter、禁用字段与密钥扫描通过 | `make validate` | 退出码 `0`，输出包含 `5 个核心技能，7 条场景原则技能（共 12 个技能）` |
| SM-02 | 全量单元测试通过（构建、双端适配、校验、发布） | `make test` | 退出码 `0`，`OK` |
| SM-03 | 双端构建产物通过官方插件校验 | `make check` | 退出码 `0`，输出 `✅ check 通过`；`agy` 为 `skills 12 · rules 1 · hooks 0` |
| SM-04 | 本机双端插件安装与真实会话可见性 | `make release-install NOTE='...'`（或 `make install`）`&& tests/e2e/verify.sh tclaude <x.y.z> && tests/e2e/verify.sh agy <x.y.z>` | 双端均输出 `✅ 底线版本 v<x.y.z>`、`✅ 第 0 节语言约束可见`；`agy` 见 `spec`/`ship`/`verify` 及全部 7 条 `principle-*`；`tclaude` 见 `spec`/`verify` 且 `ship`/`init`/`docs-maintain`/`principle-*` 已隔离（`disable-model-invocation` 生效） |
