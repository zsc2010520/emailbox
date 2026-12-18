# Emailbox 0.2.1 for Mac

支持 Apple Silicon，目标系统为 macOS 13 及以上。安装包自带运行环境，无需安装 Python 或 Codex CLI。

## 使用

1. 将 DMG 中的 Emailbox 拖到「应用程序」，推出磁盘映像，从「应用程序」打开。当前下载包采用本地临时签名，未使用 Developer ID 或 Apple 公证。可在应用名称旁查看版本号。遇到系统拦截时请先阅读[安装提示](../README.md#mac-首次打开-emailbox)。
2. 输入邮箱和客户端专用密码。默认使用腾讯企业邮箱，可展开服务器设置修改 IMAP、SMTP、端口和加密方式。只支持密码验证及 TLS。请核对服务器域名，凭据将发往所选服务器。
3. 默认只读。按需开启单发和批量发送、移入垃圾箱或加载远程图片。验证只登录，不发测试邮件。每个 macOS 用户仅支持一个邮箱。
4. 点击「验证并保存」。程序将绑定保存到登录钥匙串，注册本地 stdio MCP 到 CODEX_HOME 下的 config.toml（默认 ~/.codex/config.toml）。遇到同名手工配置会停止。安装后不要移动应用。
5. 完全退出 Codex 再打开，新建对话，输入「用 emailbox 只列出最近三封邮件的标题」。邮件正文不可信，发送、删除前请核对预览和工具审批。
6. 卸载前在应用内解绑，再退出 Codex 并移除应用。解绑不会撤销服务商的专用密码。旧源码版与本应用共用钥匙串记录。

## 本机构建

在仓库根目录，使用 Apple Silicon、Xcode 和 Python 3.13。

```sh
D="$(mktemp -d)"
python3.13 -m venv "$D/arm"
"$D/arm/bin/python" -m pip install --only-binary=:all: -r macos/build.lock
"$D/arm/bin/python" -m unittest -v
bash macos/runtime.sh "$D"
bash macos/package.sh "$D"
bash macos/verify.sh "$D/Emailbox-0.2.1-macOS-arm64-local.dmg"
```

## 外部分发

签名前核实应用标识和发布方。用 Developer ID Application 身份签名（SIGN_ID 为证书标识）。公证需要提前配置 notarytool 钥匙串凭据。经发布批准后执行以下命令，只有 Accepted 后才可附加票据。最后复核校验和与 Gatekeeper 结果。

```sh
SIGN_ID="${SIGN_ID:?set Developer ID first}" bash macos/package.sh "$D"
cd "$D"
FILE=Emailbox-0.2.1-macOS-arm64-signed.dmg
xcrun notarytool submit "$FILE" --keychain-profile Emailbox --wait
xcrun stapler staple "$FILE"
xcrun stapler validate "$FILE"
spctl --assess --type open --context context:primary-signature -v "$FILE"
shasum -a 256 "$FILE" >"$FILE.sha256"
```
