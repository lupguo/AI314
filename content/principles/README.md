# AI314 场景原则库（`content/principles/`）

本目录存放**跨项目可复用、按需加载**的场景原则技能（对标 `pstack` 的 `principle-*` 规范）。构建器会自动校验目录结构、frontmatter 与敏感密钥，统一输出至双端产物的 `skills/principle-<name>/SKILL.md`，并在常驻规则末尾生成轻量索引表（零正文常驻开销）。

## 新增场景原则技能（零代码改动）

1. 新建目录 `content/principles/principle-<name>/SKILL.md`（小写 kebab-case，≤64 字符，目录名与 frontmatter `name` 严格一致，必须以 `principle-` 开头）。
2. 包含以下结构（**源码保持平台中立，禁止手写 `disable-model-invocation`**，由 Claude 适配器按 `ai314.toml` 自动注入）：
   ```markdown
   ---
   name: principle-<name>
   description: <一句触发条件（≥10 字），供技能描述与规则索引表展示>
   ---

   # <场景名> 原则

   ## 权衡红线（Prefer X over Y）
   - Prefer ... over ...（注明适用边界，避免一刀切过度保守）

   ## 可执行检查
   - <可直接执行的 Lint / 单测 / 实查断言>

   ## 元数据
   - 来源场景：<≥2 个独立项目或高危缺陷描述>
   ```
3. 运行 `make check && make release-install NOTE='新增 principle-<name> 原则'`，构建器自动纳入 `skills/` 与规则索引，**无需修改构建器代码或任何核心 `SKILL.md`**。

## 晋升三门禁与淘汰（`prune`）

- **晋升三门禁**：
  1. 能写成可执行检查或明确权衡红线（`Prefer X over Y`），而非空泛感想。
  2. 至少 2 个独立场景证明有效，或属高危安全/数据损失类。
  3. 不会导致 Agent 过度保守或误杀合理方案。
- **淘汰审计**：配合 `/ai314:docs-maintain promote`，对长期未改变决策或已下沉为代码强制门禁的条目进行精简或删除。
