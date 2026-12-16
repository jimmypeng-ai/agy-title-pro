---
name: agy-title-pro
description: 管理 Antigravity 桌面端会话的后台自动命名：配置极简标题、任务状态与显示主题，检查运行状态与 Hook、预览或应用会话标题、固定/解锁标题、暂停/恢复自动命名、查看模型用量与切换内置模型。当用户要求管理 Antigravity 桌面端会话标题或配置本插件时使用；不用于文章标题、视频标题或文件重命名，也不在普通对话结束时由主 Agent 主动调用。
license: MIT
compatibility: Antigravity 桌面端专用；需要 Python 3.9+ 与已登录的 agy CLI。需要完整安装插件目录。Windows 上若 `python3` 指向商店占位符请改用 `python`。
metadata:
  version: "1.0.0"
---

# agy-title-pro

管理 Antigravity 桌面端后台自动命名流程。自动命名由插件根目录的 `Stop` Hook 在后台静默执行；主对话仅响应用户明确提出的主题配置、检查、预览、固定、暂停或切换内置模型请求。

## 定位入口

执行本 Skill 内的 `scripts/run.py`，它会自动定位插件根目录的后台主程序，不依赖固定安装目录名。下文 `<入口>` 表示该 `scripts/run.py` 的绝对路径。

默认会话 ID 自动读取环境变量 `$ANTIGRAVITY_CONVERSATION_ID`；需要操作其他会话时显式传入 UUID，不猜测 ID。

## 显示主题与状态

- 用户想看样式时用 `python3 <入口> themes` 离线展示。明确切换时用 `python3 <入口> configure --theme <名称>`，核对返回的 theme。全局配置在各会话下次处理时生效，不批量重命名。
- 专注 focus（默认）与紧凑 compact 显示任务状态。极简 minimal 显示类别，纯文本 plain 隐藏前缀。要求展示进度时选 focus，要求窄侧栏时选 compact。
- task_state 是任务推断结果，idle ○、active ●、waiting ◐、blocked !、done ✓。status 表示命令执行结果，renamed 不代表任务完成。不要仅因一轮结束就报告完成。
- 未建立跟踪记录时，已有手动标题无法自动识别。需要保留的标题先 lock。不要同时启用多个自动命名插件。

## 常用操作

- 检查环境、`agy` CLI 与当前会话读取：
  `python3 <入口> doctor`
- 查看配置、已跟踪会话数和最近 5 条后台命名日志：
  `python3 <入口> status`
- 查看独立模型调用用量统计：
  `python3 <入口> usage`
- 预览当前会话新标题（停在候选结果，不写入）：
  `python3 <入口> rename`
- 立即重命名当前会话并写回（仅在用户明确要求改名时使用）：
  `python3 <入口> rename --apply`
- 固定 / 解锁当前会话标题：
  `python3 <入口> lock`
  `python3 <入口> unlock`
- 暂停 / 恢复全局自动命名：
  `python3 <入口> pause`
  `python3 <入口> resume`
- 切换内置命名模型（默认 `gemini-4-hydrogen-low`，即 Gemini 4 Hydrogen 的 Low thinking effort，复用本机 Antigravity 登录，无需额外配置；可通过 `agy models` 查看当前可用内置模型，例如切换为 `gemini-4-carbon-low`）：
  `python3 <入口> configure --model gemini-4-carbon-low`
  `python3 <入口> configure --model gemini-4-hydrogen-low`

## 执行边界与返回状态

- `renamed`：新标题已写回并通过读回校验。`write_backend=conversation_service` 表示通过官方本地服务热更新（侧边栏即时刷新）；`write_backend=pbtxt_fallback` 表示降级写入 `annotations/<id>.pbtxt`（桌面端重载或同步后刷新）。
- `kept` / `unchanged`：当前标题准确、无实质变化或命中纯确认或内容相同，保持原样。
- `locked` / `manual_title`：标题受保护（手工改名后自动锁定）。仅在用户明确要求恢复自动命名或覆盖手动标题时，才执行 `unlock` 后再试。
- `stale_result`：模型生成期间对话或标题已变化，自动丢弃旧结果。
- `ambiguous_title`：与同项目已有会话重名且重试后仍无法区分，保留原名。
- `doctor` 通过不代表桌面端 `Stop` Hook 已真实触发；需在新对话结束后通过 `status` 查看日志确认。
