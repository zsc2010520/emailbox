"""Native UI uses a private pipe. No passwords in arguments or responses."""
import json
import os
import ssl
import sys
import imaplib
import smtplib
from pathlib import Path
import certifi
import emailbox
from windows import emailbox_settings as settings


def configure():
    settings.START = "# BEGIN Emailbox for macOS"
    settings.END = "# END Emailbox for macOS"
    settings.EXE = Path(sys.executable)
    settings.ARGS = []


def handle(request):
    op = request["op"]
    if op == "disconnect":
        settings.disconnect()
        return {}
    if op == "save":
        settings.bind(request["user"].strip(), request["password"],
                      request["send"], request["delete"], request["cfg"])
    elif op != "status":
        raise ValueError
    if emailbox.vault().get_password(emailbox.SERVICE, "default") is None:
        return {}
    user, _, send, delete, cfg = emailbox.account()
    return dict(user=user, send=send, delete=delete, cfg=cfg)


def serve():
    # The MCP SDK rewraps and closes the binary streams on shutdown.
    # Keep the original streams available for the frozen runtime's final flush.
    original = sys.stdin, sys.stdout
    sys.stdin = os.fdopen(os.dup(0), "r", encoding="utf-8")
    sys.stdout = os.fdopen(os.dup(1), "w", encoding="utf-8")
    try:
        emailbox.serve()
    finally:
        sys.stdin, sys.stdout = original


def main():
    configure()
    os.environ["SSL_CERT_FILE"] = certifi.where()
    if sys.argv[1:] == ["--diagnose"]:
        from PIL import Image
        assert emailbox.vault().priority and ssl.create_default_context().get_ca_certs()
        emailbox.account = lambda: ("demo@example.invalid", "", False, False, emailbox.options())
        serve()
    elif sys.argv[1:] == ["--settings"]:
        try:
            print(json.dumps(handle(json.load(sys.stdin))))
            return
        except ssl.SSLError:
            message = "TLS 验证失败，请检查服务器、端口和加密方式。"
        except (imaplib.IMAP4.error, smtplib.SMTPException):
            message = "登录失败，请检查客户端专用密码及 IMAP、SMTP 服务权限。"
        except ValueError as exc:
            message = ("Codex 配置冲突，请检查 config.toml 中已有的 emailbox 设置。"
                       if str(exc) in {"existing emailbox config", "linked config", "concurrent edit", "unrelated settings changed"}
                       else "请检查邮箱、专用密码、服务器和端口。更换服务器须重新输入密码。")
        except OSError:
            message = "连接或文件写入失败，请检查网络、服务器地址和配置目录权限。"
        except Exception:
            message = "操作失败，请检查钥匙串授权和 Codex 配置。"
        print(json.dumps({"error": message}))
    else:
        serve()


if __name__ == "__main__":
    main()
