# AGY Title Pro

在 Antigravity 桌面端的会话列表里，用一个符号标出任务进度。标题保留工作对象和目标，方便重新找到上次做到一半的事。

```text
● 登录模块 · 验证码修复
◐ 结算页 · 退款流程设计
! 发布服务 · 部署配置
✓ 用户中心 · 头像上传
○ 组件库 · 方案调研
```

默认的 **focus** 主题显示五种状态。○ 尚未开始或证据不足，● 进行中，◐ 等待你确认或补充信息，! 遇到阻碍，✓ 已交付。继续提出新要求，状态可以从完成回到进行中。

## 安装

需要 Antigravity 桌面端、已登录的 `agy` CLI 和 Python 3.9+。如果已经启用其他会话自动命名插件，请先暂停它们，避免多个 Hook 互相覆盖。旧插件的配置和标题锁不会自动导入。

```sh
git clone https://github.com/jimmypeng-ai/agy-title-pro.git
cd agy-title-pro
agy plugin install ./plugin
python3 plugin/scripts/agy_title_pro.py doctor
```

请安装完整的 `plugin` 目录，单独安装 SKILL.md 会缺少后台 Hook。安装前也可以运行 `python3 plugin/scripts/agy_title_pro.py themes` 离线查看样式。Windows 可将 python3 换成 py -3。

安装后新建一个桌面会话，完成一轮具体任务，稍等片刻，再运行 `python3 plugin/scripts/agy_title_pro.py status` 查看最近记录。doctor 只检查环境，实际触发以日志和侧边栏为准。

## 四套主题

|主题|同一条会话的示例|符号的含义|
|---|---|---|
|**focus** 专注|● 登录模块 · 验证码修复|动态进度，默认|
|**minimal** 极简|◇ 登录模块 · 验证码修复|固定类别，如开发 ◇、设计 ✦、调研 ◎|
|**compact** 紧凑|● 登录模块｜验证码修复|动态进度，适合窄侧栏|
|**plain** 纯文本|登录模块 · 验证码修复|隐藏符号，仍记录进度|

可以直接对 Agent 说「用 agy-title-pro 切换到紧凑主题」，也可以在仓库根目录执行以下命令。

```sh
python3 plugin/scripts/agy_title_pro.py configure --theme compact
python3 plugin/scripts/agy_title_pro.py rename <会话UUID>
python3 plugin/scripts/agy_title_pro.py rename <会话UUID> --apply
```

将 `<会话UUID>` 替换为实际 ID，在有 ANTIGRAVITY_CONVERSATION_ID 的环境中可省略。第二行只预览，第三行才写入。主题对后续处理的会话生效，不批量改写历史。已缓存主题且正文未变时，在本地重新排版，无需调用模型。

## 常用操作

以下参数接在 `python3 plugin/scripts/agy_title_pro.py` 后。

|参数|用途|
|---|---|
|`lock <会话UUID>` / `unlock <会话UUID>`|固定标题或恢复自动更新|
|`pause` / `resume`|全局暂停或恢复|
|`status` / `usage --days 7`|检查配置和最近事件，或查看模型用量|
|`configure --model gemini-4-carbon-high`|切换到 Carbon High。可选模型以本机 agy models 为准|
|`configure --model gemini-4-hydrogen-low`|恢复默认低开销模型|
|`configure --no-allow-pbtxt-fallback`|只允许通过本地会话服务写入|

## 何时会改名

- 桌面端一轮正常结束后，Stop Hook 启动后台进程。进度来自对话中的证据，属于模型推断，可能误判。没有实时读取构建、部署或工单状态。取消、错误终止和子会话会跳过。
- 已建立跟踪记录后，检测到外部改名会锁定标题。首次跟踪前无法判断旧标题由谁设置，重要会话建议提前 lock。
- 写回前复核会话内容、标题、主题、锁和暂停状态。写回后读回确认。若本地服务不可用，默认回退到 annotations 下的 pbtxt 文件，侧边栏可能需要重载。
- 不确定如何区分同项目的重名标题时，保留原名。原样重复的事件不会重复调用模型。

## 数据与开发

插件通过本机已登录的 agy CLI 将标题、项目名提示、首个目标及近期对话摘录交给所选模型处理，可能消耗模型额度。默认取最近五轮，必要时因重名或格式问题重试。敏感工作前请暂停。配置、标题、命名理由、状态、日志和用量保存在 `~/.gemini/antigravity/plugin_data/agy-title-pro`，可用 `AGY_TITLE_PRO_DATA` 指定独立目录。日志可能包含敏感内容，分享前请脱敏。

```sh
python3 -m unittest discover -s plugin/tests -v
```

测试使用临时目录与模拟后端。主题定义见 [themes.py](plugin/scripts/themes.py)，命名与状态判断见 [naming.md](plugin/prompts/naming.md)，管理入口见 [SKILL.md](plugin/skills/agy-title-pro/SKILL.md)。

非官方社区插件。基于 [oil-oil/oil-agy-title](https://github.com/oil-oil/oil-agy-title/tree/f55d3d915d384bd6eee1005d17a1a5c9139696a4) 改造，保留上游版权声明，按 [MIT](LICENSE) 许可分发。
