<p align="center">
  <img src="assets/readme/hero.gif" width="100%" alt="AGY Title Pro：登录模块的验证码修复从等待确认变为完成">
</p>

`AGY Title Pro` 是 Antigravity 桌面端插件，包含 `Stop` Hook 与配套管理 Skill。每轮对话结束后，后台用独立轻量模型提取主题并推断当前任务状态，默认按系统首选语言生成会话标题，无需配置 API Key。

[查看静态 SVG 预览](assets/readme/hero.svg)（右侧彩色状态胶囊仅供示意，插件只更新标题文字与前缀符号）。

> 非官方社区插件，与 Google 及 Antigravity 无隶属关系。基于 [oil-oil/oil-agy-title](https://github.com/oil-oil/oil-agy-title/tree/f55d3d915d384bd6eee1005d17a1a5c9139696a4) 改造，由本项目独立维护。

## 为什么做这个插件

比如你先排查登录模块的验证码报错，修完顺手切去补单测，侧栏往往还停在最初的 `Fix login verification bug`。会话一多或中途换了重点，侧栏很难分辨每条会话的对象与进度：

- **对象与状态前置**：内部统一提取 `类别 对象｜目标`，本地按主题渲染任务状态或类别符号，看一眼侧栏就能区分哪条在等待确认、哪条已交付。
- **跟随系统语言**：`system` 模式按系统首选语言输出标题，保留产品名与代码标识符。切回 `auto` 或固定语言代码也可按需控制。
- **保护手动改名**：建立跟踪基线后，一旦检测到外部手动修改标题，自动锁定该会话。首次跟踪前无法识别旧标题来源，需要保留的已有标题请先手动 `lock`。
- **克制调用**：纯确认回复（「好的」「继续」「ok」）在已有缓存主题、基线未变、无附件且尚无新助手回复结论时，最多连续跳过两轮。已缓存主题且对话未变时切换样式仅在本地重排，不重复调模型。用户取消、报错终止、子代理与已归档会话直接跳过。

```text
Fix login verification bug     # 初始标题，看不出具体模块与当前进度
◐ 登录模块 · 验证码修复         # 等待你确认方案或补充信息
✓ 登录模块 · 验证码修复         # 确认执行并交付后更新为完成
```

## 五种状态、四套主题与标题语言

任务状态由模型按对话进展推断，不读取构建、部署或工单系统。后续继续推进时，状态也可从 `✓` 回到 `●`：

`○` 未开始或证据不足 · `●` 进行中 · `◐` 等待确认或补充 · `!` 遇到阻碍 · `✓` 已交付

| 主题 | 标题示例 | 前缀与格式 |
| --- | --- | --- |
| `focus`（默认） | `◐ 登录模块 · 验证码修复` | 动态任务状态 + 中点分隔 |
| `compact` | `◐ 登录模块｜验证码修复` | 动态任务状态 + 全角竖线，适合窄侧栏 |
| `minimal` | `◇ 登录模块 · 验证码修复` | 固定类别符号（开发 `◇`、视频 `▷`、调研 `◎`、文档 `¶`、日程 `□`、设计 `✦`、环境 `⌘`、讨论 `◦`） |
| `plain` | `登录模块 · 验证码修复` | 无前缀符号，后台照常记录状态 |

语言模式支持 `system`（跟随系统首选语言，读取不到时回退对话语言）、`auto`（跟随近期用户输入语言）及 `zh-CN`、`zh-TW`、`en`、`ja` 等语言代码。中日韩标题启用基础字符校验，未按目标语言输出时返回 `language_mismatch` 并保留原名。修改语言或主题只作用于后续触发的轮次，不会自动翻译或批量改写所有历史记录。

## 后台工作流程

1. **非阻塞派生**：`Stop` Hook 同步触发后快速派生独立后台进程并返回 `{}`，不阻塞主对话，通过 `AGY_TITLE_PRO_WORKER` 与桌面会话路径防止递归触发。
2. **超时复核重试（v1.2.0）**：后台命名遇到超时或 `print_timeout` 时，等待 1.5 秒并复核会话与锁状态。仍有效时缩减上下文最多重试 1 次（单次预算从 60 秒增至 75 秒）。手动 `rename` 不自动重试。
3. **双通道写回与同步校验**：写回前复核标题未变，写回后读回校验。优先调用本地 `ConversationService/UpdateConversation` 更新。缺少本地服务环境变量时原子写入 `~/.gemini/antigravity/annotations/<id>.pbtxt`，并在后续轮次记录 `sync_pending` 按需对齐服务状态。`status` 中的 `desktop_sync`（`service_confirmed` / `indexed` / `pending` / `unverified`）仅反映服务与本地索引状态，插件不抢焦点、不模拟按键、不直接改写桌面数据库，也不保证界面刷新时间。

## 安装

依赖：Antigravity 桌面端、已登录的 `agy` CLI、Python 3.9+。安装前请先暂停其他自动命名插件，避免 Hook 互相覆盖。旧插件的配置与标题锁不会自动导入。

> 必须安装完整 `plugin` 目录（含 `hooks.json` 与 `plugin.json`），单独安装 `SKILL.md` 不会加载 `Stop` Hook。

### 方式一：发给 Antigravity 自动安装

```text
请帮我安装这个 Antigravity 完整插件（包含 Stop Hook，不要只安装 Skill）：https://github.com/jimmypeng-ai/agy-title-pro ，把仓库里的 plugin 目录安装到全局插件目录后运行一次 doctor 检查。
```

### 方式二：命令行安装

```sh
git clone https://github.com/jimmypeng-ai/agy-title-pro.git
cd agy-title-pro
agy plugin install ./plugin
python3 plugin/scripts/agy_title_pro.py doctor
```

## 日常怎么用

装好后无需点名调用，每轮结束自动运行。需要调整设置时直接对 Antigravity 说：

- 「检查 agy-title-pro 的运行状态和 Hook」 / 「展示可选的标题主题」
- 「把会话标题主题改成紧凑模式」 / 「把标题语言改成英文」 / 「让会话标题跟随系统语言」
- 「预览当前对话的新标题」 / 「给当前对话重新命名」
- 「锁定当前会话标题」 / 「解锁当前会话标题」
- 「暂停自动命名」 / 「恢复自动命名」 / 「查看自动命名模型用量」
- 「把命名模型换成 `gemini-4-carbon-low`」或切回 `gemini-4-hydrogen-low`

也可在终端调用 Skill 入口或仓库脚本，先执行只读检查与预览：

```sh
RUN="$HOME/.gemini/config/plugins/agy-title-pro/skills/agy-title-pro/scripts/run.py"

python3 "$RUN" doctor                           # 检查环境、agy CLI 与当前会话读取
python3 "$RUN" status                           # 查看配置、已跟踪会话数与最近 5 条日志
python3 "$RUN" themes                           # 离线预览四套主题与五种状态示例
python3 "$RUN" usage --days 7                   # 统计命名模型调用与 token 用量（未传时统计 30 天）
```

其余可选命令按需单独运行 `python3 "$RUN" <参数>`，请勿整块复制执行会修改配置或写回标题的写入命令。手动终端通常没有 `ANTIGRAVITY_CONVERSATION_ID`，请把 `[会话UUID]` 替换为实际会话 UUID（存在于该环境变量内时才可省略）：

| 参数 | 用途 |
| --- | --- |
| `configure --theme compact` | 切换主题：`focus` / `compact` / `minimal` / `plain` |
| `configure --language zh-CN` | 设置语言：`system` / `auto` / `zh-CN` / `en` / `ja` 等 |
| `configure --model gemini-4-carbon-low` | 切换命名模型 |
| `configure --agy-bin /path/to/agy` | 指定 `agy` 可执行文件路径 |
| `configure --no-retry-on-timeout` | 关闭后台超时重试（`--retry-on-timeout` 恢复） |
| `configure --no-allow-pbtxt-fallback` | 禁用 `.pbtxt` 降级写入（`--allow-pbtxt-fallback` 恢复） |
| `rename [会话UUID]` | 仅预览候选标题，不写入 |
| `rename [会话UUID] --apply` | 立即生成并写回标题 |
| `lock [会话UUID]` | 锁定标题，跳过后续自动改名 |
| `unlock [会话UUID]` | 解除标题锁定 |
| `pause` / `resume` | 全局暂停或恢复自动命名 |

在仓库根目录调试时，将 `"$RUN"` 替换为 `plugin/scripts/agy_title_pro.py` 即可。

## 默认模型与额度说明

内置模型初始设为 `gemini-4-hydrogen-low`（Gemini 4 Hydrogen，Low thinking effort），直接复用本机已登录的 Antigravity 账号，消耗账号内对应模型额度。仅当当前配置为默认模型、该模型不被当前 `agy` CLI 识别且本次调用剩余时间足够时，才会从 `agy models` 的轻量候选列表自动回退。超时重试与同项目重名消歧重试会增加额外调用。可先运行 `agy models` 查看可用列表，再用 `configure --model <模型名>` 切换。

## 测试与排查

运行单元测试（仅使用 Python 标准库与模拟后端，不调用真实模型、不改动真实会话）：

```sh
python3 -m unittest discover -s plugin/tests -v
```

排查后台命名时：

1. 运行 `python3 "$RUN" doctor`，确认 `agy_ok: true`、`hooks_file_exists: true`（`doctor` 仅检查环境，不代表桌面 `Stop` Hook 已触发）。
2. 新建桌面会话完成一轮具体对话，稍后运行 `python3 "$RUN" status`，核对 `recent_events` 中的状态（`renamed` / `kept` / `locked` / `timeout_exhausted` / `language_mismatch`）、`write_backend` 与 `desktop_sync`。
3. 本地配置、会话状态、审计日志与用量账本保存在 `~/.gemini/antigravity/plugin_data/agy-title-pro/`（可通过 `AGY_TITLE_PRO_DATA` 覆盖）。若侧栏未即时更新，请手动刷新或重载桌面端。

## 数据、兼容范围与限制

- **数据与隐私边界**：命名时通过本机 `agy` CLI 联网调用 Antigravity 模型服务，发送当前标题、项目名提示、首轮目标与近期对话摘录（最近 5 轮），遇到同项目重名重试时还会附带冲突标题。处理敏感内容前请先执行 `pause`。本地状态与日志记录会话标题、状态原因及错误信息，请勿直接分享未脱敏的日志或数据目录内容。
- **历史与重名边界**：仅对后续产生新轮次的会话生效，不批量扫描或自动翻译旧记录。同项目内重名且重试后仍无法区分时保留原名。
- **平台兼容**：仅适用于 Antigravity 桌面端。已在 macOS 完成本机验证。Windows 与 Linux 仅做代码兼容，尚未在目标桌面环境实测。Windows 终端若 `python3` 指向商店占位程序，请改用 `py -3` 或 `python`。

## 参与开发与延伸阅读

参与开发与验收规范见 [CONTRIBUTING.md](CONTRIBUTING.md)。内部脚本与规则见 [themes.py](plugin/scripts/themes.py)、[naming.md](plugin/prompts/naming.md)、[SKILL.md](plugin/skills/agy-title-pro/SKILL.md)，上游参考版本见 [oil-oil/oil-agy-title@f55d3d9](https://github.com/oil-oil/oil-agy-title/tree/f55d3d915d384bd6eee1005d17a1a5c9139696a4)。
