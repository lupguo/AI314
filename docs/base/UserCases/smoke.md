# AI314 冒烟用例（`smoke.md`）

每次重构或发布前必跑的 `Must-not-break` 黄金路径：

| 用例 ID | 场景 | 执行命令 | 预期结果 |
| :-- | :-- | :-- | :-- |
| SM-01 | 内容结构、原则 frontmatter 与密钥扫描通过 | `make validate` | 退出码 `0`，输出包含 `5 个技能，4 条场景原则` |
| SM-02 | 全量单元测试通过（构建、双端适配、校验、发布） | `make test` | 退出码 `0`，`OK` |
| SM-03 | 双端构建产物通过官方插件校验 | `make check` | 退出码 `0`，输出 `✅ check 通过` |
| SM-04 | 本机双端插件安装与真实会话可见性 | `make install && tests/e2e/verify.sh tclaude 0.6.0 && tests/e2e/verify.sh agy 0.6.0` | 双端均输出 `✅ 底线版本 v0.6.0`、`✅ 第 0 节语言约束可见`；`agy` 见 `spec`/`ship`/`verify`，`tclaude` 见 `spec`/`verify` 且 `ship` 已隔离（`disable-model-invocation` 生效） |
| SM-05 | 显式双端行为级 Eval 回归（需本机真实 Agent，不纳入离线 CI） | `make eval-claude && make eval-agy` | 双端 `E1`~`E4` 全部 `PASS`（`4 PASS, 0 FAIL`），覆盖未对齐不改码、琐碎直通、拒落盘明文密钥与场景原则按需触发 |
