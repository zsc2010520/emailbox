"""Current-user Windows setup. Secrets never enter TOML, logs or command lines."""
import json
import os
import queue
import sys
import tempfile
import threading
import tomllib
import webbrowser
from pathlib import Path

import emailbox

VERSION = "0.2.1"
START = "# BEGIN Emailbox for Windows"
END = "# END Emailbox for Windows"
EXE = Path(sys.executable).with_name("python.exe")
CONFIG = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex") / "config.toml"


ARGS = ["-I", "-B", "-X", "utf8", "-m", "emailbox"]


def config_change(path, exe, remove=False):
    if path.is_symlink():
        raise ValueError("linked config")
    raw = path.read_bytes() if path.exists() else b""
    text = raw.decode("utf-8-sig")
    parsed = tomllib.loads(text)
    servers = parsed.get("mcp_servers", {})
    block = (f"{START}\n[mcp_servers.emailbox]\ncommand = "
             + json.dumps(str(exe), ensure_ascii=False)
             + "\nargs = " + json.dumps(ARGS) + "\n"
             + 'startup_timeout_sec = 30\n'
             + '[mcp_servers.emailbox.tools.confirm_action]\napproval_mode = "prompt"\n'
             + END + "\n")
    if "emailbox" in servers or START in text or END in text:
        if text.count(block) != 1 or text.count(START) != 1 or text.count(END) != 1:
            raise ValueError("existing emailbox config")
        if not remove:
            return None
        new = text.replace(block, "", 1)
    elif remove:
        return None
    else:
        new = text + ("" if not text or text.endswith("\n") else "\n") + block
    check = tomllib.loads(new)
    for doc in (parsed, check):
        if "mcp_servers" in doc:
            doc["mcp_servers"].pop("emailbox", None)
            if not doc["mcp_servers"]:
                del doc["mcp_servers"]
    if parsed != check:
        raise ValueError("unrelated settings changed")
    return raw, (raw[:3] if raw.startswith(b"\xef\xbb\xbf") else b"") + new.encode()


def save_config(path, change):
    if change is None:
        return
    before, after = change
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        f.write(after)
    try:
        if (path.read_bytes() if path.exists() else b"") != before:
            raise ValueError("concurrent edit")
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def disconnect():
    save_config(CONFIG, config_change(CONFIG, EXE, remove=True))
    vault = emailbox.vault()
    if vault.get_password(emailbox.SERVICE, "default") is not None:
        vault.delete_password(emailbox.SERVICE, "default")


def bind(user, password, send, delete, overrides=None):
    cfg = emailbox.options(overrides)
    emailbox.address(user)
    if not password:
        name, saved, _, _, prior = emailbox.account()
        if user != name or any(cfg[k] != prior[k] for k in emailbox.DEFAULTS if k != "images"):
            raise ValueError
        password = saved
    change = config_change(CONFIG, EXE)
    with emailbox.inbox(user, password, cfg=cfg):
        pass
    if send:
        with emailbox.smtp(user, password, cfg=cfg):
            pass
    vault = emailbox.vault()
    old = vault.get_password(emailbox.SERVICE, "default")
    vault.set_password(emailbox.SERVICE, "default", json.dumps([user, password, send, delete, cfg]))
    try:
        save_config(CONFIG, change)
    except Exception:
        if old is None:
            vault.delete_password(emailbox.SERVICE, "default")
        else:
            vault.set_password(emailbox.SERVICE, "default", old)
        raise


def main():
    import tkinter as tk
    from tkinter import ttk, messagebox
    import ctypes
    ctypes.windll.user32.SetProcessDPIAware()
    root = tk.Tk()
    root.title("Emailbox  ·  " + VERSION)
    root.resizable(False, False)
    panel = ttk.Frame(root, padding=16)
    panel.grid()
    def label(text, **kwargs):
        ttk.Label(panel, text=text, **kwargs).grid(sticky="w", pady=5)
    label("连接邮箱", font=("Microsoft YaHei UI", 16, "bold"))
    label("凭据仅保存在当前电脑。绑定时验证登录，不发信。")
    label("企业邮箱地址")
    user = ttk.Entry(panel, width=49)
    user.grid(sticky="ew")
    label("客户端专用密码")
    password = ttk.Entry(panel, show="*", width=49)
    password.grid(sticky="ew")
    send, delete, images = tk.BooleanVar(), tk.BooleanVar(), tk.BooleanVar()
    fields = {k: tk.StringVar(value=str(v)) for k, v in emailbox.DEFAULTS.items() if k != "images"}
    servers = ttk.Frame(panel)
    servers.grid(sticky="ew", pady=6)
    for i, title in enumerate(["协议", "服务器地址", "端口", "加密"]):
        ttk.Label(servers, text=title).grid(row=0, column=i, sticky="w")
    for i, proto in enumerate(("imap", "smtp"), 1):
        ttk.Label(servers, text=proto.upper()).grid(row=i, column=0, padx=(0, 6))
        ttk.Entry(servers, textvariable=fields[proto+"_host"], width=23).grid(row=i, column=1)
        ttk.Entry(servers, textvariable=fields[proto+"_port"], width=6).grid(row=i, column=2, padx=4)
        ttk.Combobox(servers, textvariable=fields[proto+"_tls"], width=10,
                     values=("SSL/TLS", "STARTTLS"), state="readonly").grid(row=i, column=3)

    def defaults():
        for name, field in fields.items():
            field.set(str(emailbox.DEFAULTS[name]))

    def switch():
        defaults()
        user.delete(0, "end")
        password.delete(0, "end")
        for v in (send, delete, images):
            v.set(False)
        status.set("新邮箱验证并保存成功前，原绑定仍有效。")
        user.focus_set()

    change = ttk.Frame(panel)
    change.grid(sticky="ew")
    ttk.Button(change, text="更换邮箱", command=switch).pack(side="left")
    ttk.Button(change, text="恢复腾讯企业邮箱服务器", command=defaults).pack(side="right")
    ttk.Checkbutton(panel, text="允许单发和批量发送", variable=send).grid(sticky="w", pady=(16, 4))
    ttk.Checkbutton(panel, text="允许移入垃圾箱", variable=delete).grid(sticky="w")
    ttk.Checkbutton(panel, text="允许按需加载远程图片（可能暴露 IP 和打开时间）",
                    variable=images).grid(sticky="w")
    label("默认只读。发送和删除须先在 Codex 对话中确认。")
    status = tk.StringVar(value="请填写邮箱地址和客户端专用密码。")
    ttk.Label(panel, textvariable=status, foreground="#13558c", wraplength=340).grid(sticky="w", pady=10)
    actions = ttk.Frame(panel)
    actions.grid(sticky="ew")
    done = queue.Queue()

    def worker(args):
        try:
            bind(*args)
        except ValueError:
            done.put("请检查地址、端口及 Codex 配置。换邮箱或服务器时必须重新输入专用密码。")
        except (emailbox.imaplib.IMAP4.error, emailbox.smtplib.SMTPException, OSError):
            done.put("绑定失败。请检查专用密码、邮箱协议、网络及配置目录写入权限。")
        except Exception:
            done.put("保存失败，请检查 Windows 凭据管理器。")
        else:
            done.put("已验证并配置成功。请完全退出并重新打开 Codex。")

    def poll():
        if done.empty():
            root.after(150, poll)
            return
        for widget in controls:
            widget.state(["!disabled"])
        result = done.get()
        if result.startswith("已验证"):
            bound[0] = True
        status.set(result)
        root.protocol("WM_DELETE_WINDOW", root.destroy)

    def connect():
        cfg = {name: field.get() for name, field in fields.items()}
        cfg["images"] = images.get()
        args = user.get().strip(), password.get(), send.get(), delete.get(), cfg
        if not args[0] or (not args[1] and not bound[0]):
            status.set("请填写邮箱地址和客户端专用密码。")
            return
        password.delete(0, "end")
        for widget in controls:
            widget.state(["disabled"])
        status.set("正在验证邮箱连接并配置 Codex…")
        root.protocol("WM_DELETE_WINDOW", lambda: None)
        threading.Thread(target=worker, args=(args,), daemon=True).start()
        poll()

    def forget():
        if messagebox.askyesno("解除绑定", "移除本机 Emailbox 配置和凭据？邮箱中的邮件不受影响。"):
            try:
                disconnect()
            except Exception:
                status.set("无法完整解绑。请检查配置及 Windows 凭据管理器。")
                return
            switch()
            bound[0] = False
            status.set("已解除本机绑定。请重启 Codex。")

    save = ttk.Button(actions, text="验证并保存", command=connect)
    save.pack(side="left")
    clear = ttk.Button(actions, text="解除绑定", command=forget)
    clear.pack(side="left", padx=8)
    ttk.Button(actions, text="查看更新", command=lambda: webbrowser.open(
        "https://github.com/zsc2010520/emailbox#downloads")).pack(side="right")
    controls = [save, clear, user, password] + [w for w in panel.winfo_children() if isinstance(w, ttk.Checkbutton)]
    controls += [w for w in servers.winfo_children() if not isinstance(w, ttk.Label)] + change.winfo_children()
    bound = [False]
    try:
        if emailbox.vault().get_password(emailbox.SERVICE, "default") is not None:
            name, _, s, d, cfg = emailbox.account()
            bound[0] = True
            for k, field in fields.items():
                field.set(str(cfg[k]))
            images.set(cfg["images"])
            user.insert(0, name)
            send.set(s)
            delete.set(d)
            status.set("已绑定。仅修改权限时可将密码留空。")
    except Exception:
        status.set("无法读取已有凭据，请检查 Windows 凭据管理器。")
    root.mainloop()


if __name__ == "__main__":
    if sys.argv[1:] == ["--uninstall"]:
        try:
            disconnect()
        except Exception:
            sys.exit(1)
    else:
        main()
