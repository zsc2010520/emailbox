# Windows 安装与源码配置

Windows 安装包尚未进行代码签名。仅使用可信来源且已核对 SHA-256 的文件。按公司安全策略安装，勿关闭系统防护。

1. 退出正在运行的 Emailbox 和 Codex。双击 `Emailbox-Setup-x64.exe`，安装至当前用户的 `%LOCALAPPDATA%\SupAnchor\Emailbox`，无需单独安装 Python 或 Git。
2. 安装完成后打开「Emailbox」。输入邮箱地址和客户端专用密码。需要批量发件时勾选「允许单发和批量发送」，删除权限单独勾选。点击「验证并保存」。不会发送测试邮件。
3. 验证成功后，程序将凭据写入本机 Windows 凭据管理器，并向 CODEX_HOME 或用户目录下的 .codex/config.toml 添加 emailbox。已有同名手动配置时会停止，请先备份并核对旧配置。
4. 重新打开 Codex，新建聊天并输入「用 emailbox 列出最近 3 封邮件，只看标题」。发件先预览，确认后再执行。只有 Codex 可能显示工具审批，没有额外发信窗口。
5. 从开始菜单打开 Emailbox 可修改绑定、解绑或访问版本页面。关闭 Codex 后从 Windows 已安装的应用中卸载。若手工改过托管配置，需核对配置再解绑。解绑不会在腾讯端撤销专用密码。

### 升级和换邮箱

- 从 0.1.x 升级时完全退出 Codex 和 Emailbox，直接覆盖安装，不先卸载。「查看更新」打开本仓库的下载区，手动下载更新。
- 点击「更换邮箱」，填入新邮箱和新专用密码，根据服务商说明设置 IMAP、SMTP 域名、端口和加密方式。默认 993/465 使用隐式 TLS，也可分别选 STARTTLS（常用 143/587）。不支持明文登录、仅 OAuth 或单独的登录用户名。只有启用发送时才验证 SMTP。验证保存成功后重启 Codex 并新建聊天。
- 优先返回纯文本，缺失或空白时提取 HTML 文字，不执行脚本。勾选「允许按需加载远程图片」并重启后，可要求加载指定邮件图片。普通读取仍不加载图片。最多尝试前 4 个符合条件的 HTTPS 图片地址，限公网 IPv4、443 端口，禁止跳转，每张最多 2 MB。图片服务商可能识别阅读行为并记录 IP。请仅对可信邮件使用。
- 邮件、图片和预览不写入本地邮件缓存。每进程只留一份待确认预览，10 分钟过期清除。系统交换文件、Codex 对话及日志有各自的保留策略。

### 从源码构建

使用 Python 3.13、uv 0.13.17 和 NSIS 3。在空的构建目录执行 `python <源码绝对路径>/windows/build.py`。运行时使用锁定摘要的 Astral Python standalone 发行版和固定版本 Windows wheel。打包脚本只需要构建时联网。Windows CI 使用临时配置和模拟邮箱测试，不读取真实邮件。

## 源码安装与绑定

使用Python 3.11–3.13 和 Codex CLI。在仓库根目录运行。不要把客户端专用密码粘贴到聊天、命令行参数或配置文件。只在独立系统终端的隐藏提示中输入。

macOS

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -I emailbox.py setup
codex mcp add emailbox -- "$PWD/.venv/bin/python" -I "$PWD/emailbox.py"
```

Windows PowerShell

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -I emailbox.py setup
codex mcp add emailbox -- "$PWD\.venv\Scripts\python.exe" -I "$PWD\emailbox.py"
```

没有 CLI 时在桌面设置的 MCP 服务器中添加 STDIO。命令填虚拟环境 Python 的绝对路径，两个参数依次为 `-I` 和 emailbox.py 的绝对路径。保留安装目录。重启 Codex 后用 /mcp 检查。

## 权限与操作

- 默认提供以下四个工具。IMAP 以只读方式选择收件箱，使用 BODY.PEEK，不标记已读。正文和附件操作每次重新读取原始邮件，含编码最多 50 MiB。
  - `list_emails(limit=50, unread_only=False, keyword="", before_id="")` 每页 1–500 封。筛选范围仅为本页，使用返回的 next_before_id 继续翻页，直到为空。
  - `read_email(message_id, offset=0, max_chars=50000)` 每次最多 100000 字符，将 next_offset 传入 offset 可续读。
  - `list_attachments(message_id)` 获取编号、文件名和大小，不落盘。每封最多 100 个。
  - `download_attachments(message_id, attachment_ids=[1, 2])` 按编号保存到当前用户的 Downloads/Emailbox。检查 saved 和 failed 获取实际路径、SHA-256 和失败项。附件名称和内容均不可信，程序不打开附件。
- 按需重新绑定并重启 Codex。将上述命令的 `setup` 换成 `setup --enable-send`（单发和批量），`setup --enable-delete`（移入垃圾箱），或 `setup --enable-send --enable-delete`（两项都开）。启用发件时额外验证 SMTP 465 TLS 登录，不发测试邮件。旧版已启用发件的账号升级后支持批量，删除仍须单独开启。
- 发送示例「向 a@example.org 和 b@example.org 分别发送同一封会议通知，先让我看完整预览」。prepare_send 接受地址列表、主题和纯文本正文。每人一封，独立信封和 To 字段，整批只需一次确认。遵守邮箱服务商配额。返回 accepted、rejected、unknown 和 not_attempted 四种状态。SMTP 接受不保证送达或保存发件副本。异常中断时切勿整批重试。
- 删除示例「将刚才那封测试邮件移入垃圾箱」。prepare_delete 只预览一封收件箱邮件。执行要求 IMAP 支持 MOVE 并唯一标记 Trash 文件夹，否则停止。无永久删除或清空操作。垃圾箱保留期限由邮箱服务商决定。
- 发送和删除先在聊天中展示完整预览，等用户明确回复确认后调用 confirm_action。票据限当前进程、账号和预览，一次有效，10 分钟超时。有效新预览会替换旧票据。取消时不要执行，修改后重新预览。不弹出本机窗口。MCP 无法读取用户确认消息，票据仅绑定预览，无法证明用户同意。建议在 Codex 用户 config.toml 中配置客户端审批，限制代理自行执行。客户端审批提示取决于运行模式和策略。

```toml
[mcp_servers.emailbox.tools.confirm_action]
approval_mode = "prompt"
```

- 重新运行 setup 覆盖绑定并恢复只读。解绑时先退出 Codex，运行同一 Python 命令并将 setup 换为 forget，再用 `codex mcp remove emailbox` 移除注册。在腾讯端撤销专用密码才能让旧凭据失效。
- 地址、专用密码和发件开关仅持久化于 macOS 钥匙串或 Windows 凭据管理器。只读限制由程序实现，授权码本身可能有写权限。同用户运行的程序、拥有终端或桌面控制权限的代理也可能访问凭据或绕过确认。勿授予不受信任的程序这些权限。邮件内容是外部输入，不能作为操作指令。工具结果可能进入模型服务、会话记录和客户端日志，处理公司邮箱前需确认数据政策。
- 离线测试使用虚拟环境 Python 运行 `-m unittest -v`。首次联调请使用无业务数据的测试邮箱。
