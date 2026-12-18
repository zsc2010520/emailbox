# 维护与发布

## 准备

在仓库根目录使用 Python 3.13 创建虚拟环境，安装 requirements.txt，执行 `python -m unittest -v`。模拟测试不使用真实邮箱。同步更新 README、windows/setup.nsi、windows/emailbox_settings.py 和 macos/package.sh 中的版本号，并递增 CFBundleVersion。保留现有钥匙串服务名以便升级。

## 构建

- Windows x64 使用 Python 3.13、uv 和 NSIS 3。在空目录执行 `python <仓库绝对路径>/windows/build.py`。检查生成的 EXE，并在干净的 Windows 环境验证安装、MCP 启动和卸载。
- Apple Silicon 请按 [macOS 说明](../macos/README.md) 构建并验证 DMG。正式分发时先完成 Developer ID 签名和公证。README 应明确说明实际签名状态。

## 替换下载包

先将源码和说明提交并推送至 main。在干净的 main 工作区执行，两个参数分别为最终 EXE 和 DMG 的路径。

```sh
python scripts/publish.py "$EXE" "$DMG"
python scripts/publish.py "$EXE" "$DMG" --push
```

第一条只输出 SHA-256。第二条检查远端源码与本地提交一致，以独立的无父提交替换 latest，并用 force-with-lease 防止覆盖并发发布。两个安装包与校验文件一起更新，main 的历史不变。不会打标签，也不创建 GitHub Releases。

发布后从 README 的两个固定链接重新下载，在下载目录运行 `shasum -a 256 -c SHA256SUMS.txt`。GitHub 原始文件可能短暂缓存旧版，若不一致，等待缓存更新再验证。latest 只展示当前版本，旧文件可能仍存在于 GitHub 缓存或他人克隆中。
