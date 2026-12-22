---
name: worktree
description: 仅当用户显式调用 /ai314:worktree 时使用：启动隔离开发 worktree（start）或在 DoD 绿灯后收口并安全清理 worktree（close/finish）。
---

# AI314 Worktree 隔离开发与收口

仅在用户显式调用 `/ai314:worktree` 时执行。先按 L0 §0 锁定目标 Git 仓库 `<repo_root>`（多仓父目录模糊时先确认，严禁在非 Git 父目录创建 `.worktrees/`）。支持 `start`（启动隔离工作树）与 `close` / `finish`（验证收口并清理）两种模式。

## 模式 A：`start <slug/branch>`

1. **目录与忽略校验**：
   - 优先复用 `<repo_root>/.worktrees/` 或 `<repo_root>/worktrees/`，默认落于 `<repo_root>/.worktrees/<slug>`。
   - 创建前执行 `git -C "<repo_root>" check-ignore -q .worktrees`；若未忽略，先在 `<repo_root>/.gitignore` 追加 `.worktrees/`，严禁将 worktree 目录误纳入追踪。
2. **创建分支与工作树**：
   - 基于当前主分支（或用户指定的 base）创建工作树：
     ```sh
     git -C "<repo_root>" worktree add -b <branch> .worktrees/<slug> <base>
     ```
   - 若 `<branch>` 已存在，改为直接检出：`git -C "<repo_root>" worktree add .worktrees/<slug> <branch>`。
3. **基线自检**：
   - 若新工作树缺少运行依赖，按项目类型最小化补齐。
   - 运行一次定向、精简输出的基线测试或构建命令确认环境初始健康；向用户汇报 worktree 路径、分支名与基线状态。

## 模式 B：`close` / `finish`

1. **DoD 绿灯门禁**：
   - 检查 `git -C "<repo_root>" status`，确认无遗漏未提交改动或意外临时文件。
   - 运行项目验证/测试命令（精简输出，仅失败时展开详尽日志）；**未通过前禁止合并或提 PR**。
2. **确认收口方式（不可逆操作先确认）**：
   - 展示分支提交与改动摘要，请用户明确选择：
     1. **本地合回目标分支**：切换主分支合并、复测通过后清理；
     2. **推送远程并提 PR**：附改动摘要与精简验证结果；
     3. **丢弃未合并变更**：经用户明确确认后放弃该分支。
3. **安全清理**：
   - 收口完成后（若选择提 PR，先询问用户是否立即清理），执行 `git -C "<repo_root>" worktree remove <path>`（仅在用户明确确认丢弃未合并变更时才允许 `--force`）。
   - 按用户选择删除已合并的本地分支，最后执行 `git -C "<repo_root>" worktree list` 确认清理干净并汇报结果。
