---
name: stats
description: 仅当用户显式调用 /ai314:stats 时使用：查看当前项目的 AI314 效果统计（纠偏/OK/返工/卡壳率与周趋势），或通过 /ai314:stats status 查看经验采集配置与运行状态。
---

# AI314 统计与状态查询

仅在用户显式调用 `/ai314:stats` 时执行。本命令**严格只读**：不修改任何文件，也不触发 `/ai314:retro` 复盘或清理 inbox。

## 1. 定位脚本

按以下顺序查找可执行脚本 `ai314-lessons`（记为 `<SCRIPT>`）：

1. `<本 SKILL.md 所在目录>/../../hooks/ai314-lessons`（Claude Code 与 Antigravity 产物中相对布局一致）
2. `~/.gemini/config/plugins/ai314/hooks/ai314-lessons`
3. 当前生效的 ai314 插件目录下的 `hooks/ai314-lessons`

若均未找到，直接提示“未找到 `ai314-lessons` 脚本，请确认插件已正确安装（如运行 `make install`）”并结束。

## 2. 解析参数与执行

`<repo_root>` 按 L0 §0 解析（Git 仓库取 `git rev-parse --show-toplevel`；非 Git 目录含唯一子仓取该子仓；纯非 Git 目录用当前目录）。若当前位于多仓父目录且用户未指定子仓，先执行 `status` 展示各子仓概览或询问目标子仓，避免直接对父目录执行 `stats` 报错。

- **查看运行状态**：当参数为 `status`，或用户明确询问采集配置、模式、运行状态，或在多仓父目录未指定子仓时：
  ```sh
  "<SCRIPT>" status
  ```
  （若需查指定子仓状态，先 `cd "<repo_root>"` 再运行。）
- **查看效果统计（默认）**：其他情况执行 `stats`：
  - 无参数 → 全部历史
  - 参数含数字 `N` 或 `--days N` → 追加 `--days N`
  - 参数含 `--json` → 追加 `--json`
  ```sh
  "<SCRIPT>" stats --project "<repo_root>" [--days N] [--json]
  ```

## 3. 输出规则

- 原样呈现命令输出的 Markdown 统计表与趋势（或 JSON / `status` 输出），不添加冗余解读。
- 若输出提示“暂无统计数据”，仅附一行说明：可运行 `/ai314:stats status` 检查采集配置与运行状态（若用户本就询问为何为空，可直接补跑一次 `status`）。
- 若命令退出非零，原样报告错误信息与退出码。
