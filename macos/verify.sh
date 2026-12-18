#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
DISK="$1"
hdiutil verify "$DISK" >/dev/null
MOUNT=$(mktemp -d)
hdiutil attach "$DISK" -readonly -nobrowse -mountpoint "$MOUNT"
trap 'hdiutil detach "$MOUNT"' EXIT
APP="$MOUNT/Emailbox.app"
codesign --verify --deep --strict "$APP"
test -L "$MOUNT/Applications"
python3 - "$APP" <<'PY'
from pathlib import Path
import subprocess as sp, sys, json
from windows.handshake import tools_for
app = Path(sys.argv[1]) / "Contents"
exe = app / "Resources/EmailboxMCP/EmailboxMCP"
for path in app.rglob("*"):
    if path.is_symlink() or not path.is_file():
        continue
    with path.open("rb") as binary:
        magic = binary.read(4).hex()
    if magic in {"cffaedfe", "cafebabe", "cafebabf", "cefaedfe"}:
        assert sp.check_output(["lipo", "-archs", path]).strip() == b"arm64", path
for arch in ["arm64"]:
    prefix = ["arch", "-" + arch]
    command = prefix + [str(exe)]
    assert tools_for(command + ["--diagnose"]) == {"list_emails", "list_attachments", "download_attachments", "read_email"}
    msg = dict(op="save",user="invalid",password="DUMMY",send=False,delete=False,cfg={})
    result = sp.check_output(command + ["--settings"], input=json.dumps(msg).encode())
    assert "error" in json.loads(result) and b"DUMMY" not in result
    print(arch, "OK")
PY
