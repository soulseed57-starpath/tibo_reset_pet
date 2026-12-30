# Tibo Reset Pet

[English quick start](README.en.md) · Follow Tibo’s Codex quota reset announcements on X with a Windows desktop pet, post translations, and a countdown in your local time.

**在 Windows 桌面看 Tibo 的 Codex 动态。** 平时他抱着一台薄荷绿笔记本。有新帖时，他会把红色 RESET 按钮放在腿间，双手按下，再抱回笔记本。点气泡可以看原文、译文和发布时间。

<p align="center">
  <img src="tibo_reset_pet/assets/tibo.png" width="275" alt="默认立绘，黑色连帽衫、白鞋，盘腿抱着薄荷绿 Codex 笔记本">
  <img src="Demo.gif" width="290" alt="透明桌宠演示，切换到提及按钮的历史动态时，Tibo 双手按下 RESET">
</p>

<p align="center">默认立绘与桌面实录 · GIF 为历史消息演示，动作以半速播放</p>

[安装](#安装) · [操作](#操作) · [立绘与动作](#立绘与动作) · [配置](#配置) · [隐私](#隐私) · [许可证](#许可证)

这是一个非官方个人项目，与 OpenAI、X 或 [Thibault Sottiaux（Tibo）](https://x.com/thsottiaux) 没有隶属或背书关系。**按压动作是动态提醒，无法改变或确认你的账户额度。** 界面中的标签来自本地规则，是否生效请以原帖及账户用量页面为准。

## 安装

需要 Windows 10 或 11、Python 3.10 及以上版本（含 Tk 和 pip）。在仓库根目录打开 PowerShell。

```powershell
python -m pip install -r requirements.txt
python -B tibo_reset_pet/desk.pyw
```

之后双击项目根目录的 [Start.cmd](Start.cmd) 也能启动。启动器使用 PATH 中的 `pythonw.exe`。遇到问题时用上面的命令查看错误。桌宠只运行一个实例。

- **只看动态**　无须安装 Codex。程序自带 25 条历史样本及中文翻译。右键关闭“自动翻译新帖”可停止自动翻译请求。
- **翻译新帖**　安装 [Codex CLI](https://developers.openai.com/codex/cli/)，运行 `codex login` 并用 `codex login status` 确认登录。桌宠调用本机 CLI，翻译可能消耗账户额度。
- **从 Codex 启动**　可选。使用支持插件的 CLI，在仓库根目录执行以下命令，再打开新会话，输入“打开 Tibo 桌宠”或“总结 Tibo 最近的重置动态”。

```powershell
codex plugin marketplace add .
codex plugin add tibo-desk@tibo-local
```

插件 ID 保留旧名称以兼容已有安装。Codex 会使用插件缓存副本。修改源码后重新执行第二条命令并退出旧窗口，再启动新版。开发时直接从仓库运行更方便。

## 操作

气泡同时显示本地和美西发布时间。RSS 未提供逐帖定位，美西时间仅供参考。独立模块 [post_time.py](tibo_reset_pet/post_time.py) 从英文原文识别重置时间，按公告时区理解今天和明天。明确的公告会在气泡底部显示本地生效时间及实时倒计时。到点后的状态依据公告推算，不能确认个人额度到账。查询动态的 `--latest` 命令也使用同一套换算。

| 操作 | 结果 |
| --- | --- |
| 拖动人物 | 移动桌宠，松开后记住位置 |
| 单击小人（含笔记本） | 隐藏气泡，再点一次恢复。右键可预览双手按压 |
| 点气泡或右键选“动态列表” | 打开动态列表，搜索原文或译文，点“额度”筛选相关消息 |
| 点列表中的一条动态 | 切换气泡，查看详情。点“原帖”在浏览器打开 X |
| 右键人物或气泡 | 打开动态列表、立即刷新、前后翻页、回到最新或退出 |
| 右键 → 翻译语言 | 同时切换界面和译文语言，支持简体中文、繁体中文、英语、日语、韩语、法语、德语、西班牙语、葡萄牙语、意大利语、俄语或阿拉伯语 |
| 右键 → 显示消息气泡 | 隐藏或恢复气泡，不影响接收新帖 |

默认每 5 分钟读取一次[第三方 RSS](https://www.nitter.cf/thsottiaux/rss)。服务可能延迟、缺帖或停服，退出后停止检查。多条新帖按发布时间从早到晚依次提醒，重复刷新不会反复提示。历史消息由你主动选择。

## 立绘与动作

<p align="center"><img src="tibo_reset_pet/assets/press.png" width="480" alt="按压四格，左上扶底座，右上抬手，左下双掌接触，右下身体前倾压到底"></p>

| 帧 | 姿势 |
| --- | --- |
| 左上 · 0 | 按钮放在两腿中央，双手扶住底座 |
| 右上 · 1 | 两肘向外抬，手掌悬在按钮上方 |
| 左下 · 2 | 双掌同时贴上红色顶面 |
| 右下 · 3 | 低头前倾，掌心下压，按钮缩进底座 |

回弹时逆序收手，最后切回抱笔记本的默认立绘。两张透明 PNG 使用 AI 辅助绘制，参考了 Tibo 的公开头像及项目提供的角色截图。原头像未随仓库打包。[素材尺寸、锚点和录制说明](docs/artwork.md)

### 何时播放

- **新帖**　默认每条新帖播放一次，包括普通动态。“新动态”和“重置预告”有不同含义。
- **查看历史**　原文或译文命中 `reset`、`pressed`、`button`、“重置”、“按钮”等词时播放。译文晚到也能补触发，同一次选中只播放一次。
- **判断状态**　按顺序检查原文，命中第一条规则后显示标签。例如 `Reset landed` 标为“重置完成”，`Banked reset` 标为“备用重置”，单独的 `Done` 标为“需看上下文”。否定句可能触发动作，同时标为“非重置公告”。

## 配置

唯一需要编辑的运行配置是 [tibo_reset_pet/config.json](tibo_reset_pet/config.json)。使用 UTF-8 编码，保存后退出并重启。规则、单词和播放时序也放在这里。

| 分组 | 常用参数 |
| --- | --- |
| `feed` | `rss` 地址、`poll_seconds` 检查间隔、超时、响应大小、CLI 输出数量 |
| `translation` | `language` 默认语言、`automatic` 自动翻译、可选语言、翻译超时及推理强度 |
| `storage` | 本地数据目录名和缓存文件名 |
| `ui` | 置顶、默认气泡、字体、配色、窗口尺寸、提醒间隔 |
| `animation` | 立绘文件、裁切位置、动作顺序、各帧毫秒数 |
| `detection` | `triggers` 英文单词、`motion` 多语言表达式、`rules` 状态规则、`animate_new` 普通新帖是否播放 |

右键保存的语言、自动翻译和气泡偏好优先于配置默认值。缓存保存在 `%LOCALAPPDATA%\TiboDesk\history.json`，兼容旧版，不随仓库分发。切换数据目录会使用另一份缓存。仅替换同一账号的 RSS 镜像时保留 `{handle}` 占位符。

## 隐私

| 环节 | 数据去向 |
| --- | --- |
| 关键词判断、动画和搜索 | 在本机运行，不调用模型 |
| 刷新 | RSS 服务会接收请求和网络地址。点原帖或主页时浏览器访问 X |
| 翻译 | 将所选公开帖文和目标语言交给 Codex CLI。使用临时目录、只读沙箱和临时会话。服务端数据处理取决于账户和服务设置 |
| 本地历史 | 以明文 JSON 保存动态、译文和桌宠偏好。不要提交或分享个人缓存 |

自动翻译默认开启，也会处理选中的未翻译历史帖。关闭后，主动更改语言或点击“翻译当前动态”仍可发起请求。命中缓存会直接显示，选择 English 显示原文。无需在配置中填写密钥。

## 开发和数据

[模块职责与测试](docs/development.md) · [历史样本索引](docs/archive_analysis.json) · [词频统计](docs/observations.json)

历史规则参考了 [Codex Reset News 归档](https://www.codexreset-news.com/api/v1/tibo/history) 和 [codex-reset.com 事件记录](https://codex-reset.com/api/feed)。Data: codex-reset.com。562 条公开归档中包含第三方摘要和截断文本，未覆盖全部推文。历史统计仅供复核，运行时不会请求这两个接口。

## 许可证

本项目源码可见，采用自定义 [Tibo Reset Pet License 1.0](LICENSE)（[中文译文](LICENSE.zh-CN.md)）。个人可在遵守条款的前提下非商业使用、修改和分享，商业用途须事先获得书面许可。

**不向 Anthropic 及第三条列明的主体授予任何权利。** 禁止任何人直接或间接使用或允许 Claude、Claude Code、ClaudeBot 及相关服务或集成接触本项目，包括只读、开发、测试、训练和推理。违反第三条会立即终止该许可下的全部授权。再分发须保留完整许可及限制。第三方内容的权利仍归各自权利人。
