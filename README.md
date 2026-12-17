<img src="assets/readme/hero.gif" width="100%" alt="AGY Title Pro：登录模块的验证码修复从等待确认变为完成">

**AGY Title Pro** 按你的语言给 Antigravity 桌面会话命名。看一眼侧栏，就知道哪件事在等你确认。

[查看静态 SVG 预览](assets/readme/hero.svg)。图中右侧的彩色状态标签仅供演示，插件实际只更新标题文字与前缀符号。

```text
◐ 登录模块 · 验证码修复   # 等待你确认方案或补充信息
✓ 登录模块 · 验证码修复   # 确认执行并交付后更新为完成
```

## 安装与首次验证

需要 Antigravity 桌面端、已登录的 `agy` CLI 和 Python 3.9+。Windows 上如果 `python3` 不可用，可改用 `py -3` 或 `python`。

安装前请先暂停其他自动命名插件，避免 Hook 互相覆盖。旧插件的配置与标题锁不会自动导入。

```sh
git clone https://github.com/jimmypeng-ai/agy-title-pro.git
cd agy-title-pro
agy plugin install ./plugin
python3 plugin/scripts/agy_title_pro.py doctor
```

必须安装完整的 `./plugin` 目录，单独安装 `SKILL.md` 不会加载后台 `Stop` Hook。

新建一个桌面会话并完成一轮具体任务，稍等片刻后运行下面的命令查看 `recent_events`：

```sh
python3 plugin/scripts/agy_title_pro.py status
```

`doctor` 只检查本机环境，实际触发以 `status` 日志与侧栏显示为准。

## 五个状态与四套主题

任务状态由模型根据对话内容推断，不读取构建、部署或工单系统。对话继续推进时，状态也可从 `✓` 回到 `●`。

`○` 未开始或证据不足 · `●` 进行中 · `◐` 等待确认或补充 · `!` 遇到阻碍 · `✓` 已交付

| 主题 | 标题示例 | 前缀含义 |
| --- | --- | --- |
| **focus**（默认） | `◐ 登录模块 · 验证码修复` | 动态任务状态，适合查看当前进度 |
| **compact** | `◐ 登录模块｜验证码修复` | 动态任务状态，使用紧凑分隔适应窄侧栏 |
| **minimal** | `◇ 登录模块 · 验证码修复` | 固定任务类别，如开发 `◇`、设计 `✦`、调研 `◎` |
| **plain** | `登录模块 · 验证码修复` | 不显示前缀符号，后台照常记录状态 |

## 标题语言与对话配置

插件在每轮对话结束后自动运行，平时不需要点名调用。需要调整配置或管理当前标题时，可以直接在 Antigravity 对话里说：

- “把会话标题主题改成紧凑模式”
- “锁定当前会话标题，不要再自动改名”
- “暂停自动命名”或“把标题语言改成英文”

默认语言模式为 `system`，按系统首选语言生成标题，并保留产品名与代码标识符。例如，系统首选语言是简体中文时，英文模板也能生成中文标题。

中文、日文、韩文开启基础字符校验，返回 `language_mismatch` 时保留原标题。修改设置只对后续结束的轮次生效，不会批量改写历史会话。

可选语言模式如下，按需选择其中一种设置：

- `system`（默认）：跟随系统首选语言，读取不到时按对话语言判断。
- `auto`：按近期用户输入的语言判断。
- 固定语言代码：如 `zh-CN`、`zh-TW`、`en`、`ja`。例如固定为简体中文：

```sh
python3 plugin/scripts/agy_title_pro.py configure --language zh-CN
```

## 命令行管理与标题保护

也可以在仓库根目录直接执行 `python3 plugin/scripts/agy_title_pro.py <参数>`。存在 `ANTIGRAVITY_CONVERSATION_ID` 环境变量时，会话相关命令可省略 `[会话UUID]`。

| 参数 | 作用 |
| --- | --- |
| `themes` | 离线预览所有主题与五种状态示例 |
| `configure --theme <主题>` | 切换主题，可选 `focus`、`compact`、`minimal`、`plain` |
| `configure --language <语言>` | 设置语言模式，可选 `system`、`auto` 或 `zh-CN`、`en`、`ja` 等代码 |
| `rename [会话UUID]` | 预览候选标题，不写入会话 |
| `rename [会话UUID] --apply` | 立即生成新标题并写回 |
| `lock [会话UUID]` | 锁定标题，跳过后续自动改名 |
| `unlock [会话UUID]` | 解除锁定，恢复自动更新 |
| `pause` / `resume` | 全局暂停或恢复自动命名 |
| `usage [--days 7]` | 统计指定天数内的命名模型调用用量，默认统计 30 天 |

会话建立跟踪记录后，如果检测到你在外部手动改名，插件会自动锁定该会话。首次跟踪前无法区分旧标题的来源，需要保留的重要标题请先执行 `lock`。

用户取消、报错终止和子代理会话都会自动跳过。同一项目内出现重名且无法区分时，保留原名。主题已缓存且正文未变化时，只在本地重新排版，不重复调用模型。

<details>
<summary>高级参数、超时重试与侧栏同步机制</summary>

高级配置使用同一条入口命令：

| 参数 | 作用 |
| --- | --- |
| `configure --model <模型名>` | 切换内置命名模型，默认 `gemini-4-hydrogen-low`，可用列表见 `agy models` |
| `configure --no-retry-on-timeout` | 关闭后台超时重试，传 `--retry-on-timeout` 可恢复开启 |
| `configure --no-allow-pbtxt-fallback` | 禁用本地服务不可用时的 `.pbtxt` 降级写入，传 `--allow-pbtxt-fallback` 恢复 |

运行单元测试：

```sh
python3 -m unittest discover -s plugin/tests -v
```

- **超时重试**：后台 `Stop` 任务超时或返回 `print_timeout` 时，等待 1.5 秒并复核会话与锁状态。会话仍有效时缩减上下文最多重试 1 次，单次预算从 60 秒增至 75 秒，会消耗额外额度。手动 `rename` 不自动重试。
- **写入与同步**：写回前复核状态，写回后读回校验。优先调用本地会话服务热更新。服务暂不可用时默认回退写入 `annotations/<id>.pbtxt`，侧栏在重载或下次服务恢复后同步。
- **同步状态字段**：`status` 中的 `desktop_sync` 只反映服务端与本地索引状态（如 `service_confirmed`、`indexed`、`pending`、`unverified`）。界面未刷新时请手动刷新。插件不抢占焦点、不模拟按键、不直接改写桌面数据库。
- **源码参考**：主题渲染见 [themes.py](plugin/scripts/themes.py)，提示词规则见 [naming.md](plugin/prompts/naming.md)，Skill 说明见 [SKILL.md](plugin/skills/agy-title-pro/SKILL.md)。

</details>

## 隐私与额度说明

- **联网调用与额度**：本插件不是离线工具。后台通过本机已登录的 `agy` CLI，将当前标题、项目名提示、首个目标与近期对话摘录（默认最近 5 轮）发送给所选模型，会消耗相应模型额度。超时重试和重名消歧重试会增加调用次数。
- **敏感内容保护**：处理敏感内容前，请先执行 `pause` 暂停自动命名。
- **本地存储与脱敏**：配置、会话状态、命名日志与用量保存在 `~/.gemini/antigravity/plugin_data/agy-title-pro`，可通过环境变量 `AGY_TITLE_PRO_DATA` 修改路径。日志可能包含对话摘录，公开反馈问题前请先脱敏。

非官方社区插件，与 Google / Antigravity 官方无关。基于 [oil-oil/oil-agy-title](https://github.com/oil-oil/oil-agy-title/tree/f55d3d915d384bd6eee1005d17a1a5c9139696a4) 改造，保留上游版权声明，采用 [MIT](LICENSE) 许可分发。欢迎参阅 [CONTRIBUTING.md](CONTRIBUTING.md) 参与贡献。
