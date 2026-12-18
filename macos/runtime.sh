#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
D="${1:?absolute build directory required}"
"$D/arm/bin/python" -m PyInstaller --noconfirm --target-arch arm64 --paths . --name EmailboxMCP --distpath "$D/dist-arm" --workpath "$D/work-arm" --specpath "$D" --exclude-module tkinter --copy-metadata mcp --copy-metadata keyring --hidden-import anyio._backends._asyncio macos/bridge.py
