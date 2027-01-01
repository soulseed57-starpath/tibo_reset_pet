# 开发与验证

在仓库根目录运行。Windows 需要带 Tk 的 Python。测试使用临时历史和模拟翻译请求。

```powershell
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python -B tibo_reset_pet/desk.pyw --test
python -B record_demo.py
```

开发时可用 `python -B tibo_reset_pet/desk.pyw` 直接运行源码，退出已打开的桌宠后再测试另一版本。桌面快捷方式使用 Codex 插件缓存，改完源码需要重新执行 `install.cmd` 才能更新缓存。

只想查看最近动态可运行 `python -X utf8 tibo_reset_pet/desk.pyw --latest`。这个命令与桌宠共用 RSS 和备用 JSON 接口，两者都失败后读取本地记录。可选代码检查使用 `ruff check .` 和 `ruff format --check .`。

## 模块

| 文件 | 职责 |
| --- | --- |
| `install.cmd`、`install.py` | 自动安装依赖和本地 Codex 插件，以 CLI 返回的安装路径创建桌面快捷方式。命令行安装可用 `install.cmd --install` |
| `codex_cli.py` | 安装和翻译共用的 CLI 查找、登录检查和浏览器登录 |
| `desk.pyw`、`main.py` | 从源码或插件缓存启动，处理命令行选项和单实例互斥 |
| `settings.py` | 加载和校验唯一的运行配置 |
| `app.py` | 协调选择、提醒、翻译队列和 UI 更新 |
| `feed.py` | 抓取 RSS、按需从备用 JSON 接口补全动态、校验账号和数字 ID、重建原帖链接 |
| `storage.py` | 合并内置样本与用户缓存，识别新增记录，原子替换历史文件 |
| `detector.py` | 分离单词动画触发和状态分类，全程离线 |
| `translation.py` | 通过标准输入把单条消息交给 Codex CLI |
| `pet.py`、`panel.py` | 绘制角色和气泡，显示历史、搜索和右键菜单 |

网络请求与串行翻译在后台执行。Tk 主线程读取结果队列，统一更新历史和窗口。每次选择动态时重置动画标记，同一条消息的译文返回后不会重复触发。进程退出时未完成的翻译不写入缓存。

## 发布检查

- 运行测试，检查透明 GIF、右键菜单和安装后的插件目录。CI 在 Windows 上测试 Python 3.10 和 3.12。
- 发布版本号位于 `tibo_reset_pet/.codex-plugin/plugin.json`。插件市场从 `.agents/plugins/marketplace.json` 定位。插件目录随包保留两份语言版本的许可证，修改后同步根目录。
- `docs/archive_analysis.json` 的 `pattern` 是当时对应规则中从 0 开始的表达式索引。`docs/observations.json` 记录原样本词频和规则命中数。修改规则不会自动重算历史统计。
- 发布前核对第三方文本、人物形象和数据再分发权限。仓库只收录公开样本，禁止提交登录信息、个人缓存、调试输出或本地虚拟环境。遵守 [项目许可证](../LICENSE.zh-CN.md) 第三条。
