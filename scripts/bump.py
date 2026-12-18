"""Advance both installers by one patch version before building."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
FILES = ("windows/emailbox_settings.py", "windows/setup.nsi", "macos/package.sh",
         "macos/README.md", "README.md")


def version(text):
    match = re.search(r'^VERSION = "(\d+\.\d+\.\d+)"$', text, re.M)
    if not match:
        raise ValueError("Missing numeric Emailbox version")
    return match[1]


def next_version(current):
    prefix, patch = current.rsplit(".", 1)
    return f"{prefix}.{int(patch) + 1}"


def bump(root):
    sources = {name: (root / name).read_text(encoding="utf-8") for name in FILES}
    current = version(sources[FILES[0]])
    new = next_version(current)
    for name, text in sources.items():
        if current not in text:
            raise ValueError(f"Missing {current} in {name}")
        sources[name] = text.replace(current, new)
    sources["macos/package.sh"], count = re.subn(
        r"(<key>CFBundleVersion</key><string>)(\d+)(</string>)",
        lambda m: m[1] + str(int(m[2]) + 1) + m[3], sources["macos/package.sh"])
    if count != 1:
        raise ValueError("Expected one CFBundleVersion")
    for name, text in sources.items():
        (root / name).write_text(text, encoding="utf-8")
    print(f"{current} -> {new}")


if __name__ == "__main__":
    bump(ROOT)
