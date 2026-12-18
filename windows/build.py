"""Build with Python 3.13, uv and NSIS 3. Run in a clean build directory."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import urllib.request

HERE = Path(__file__).resolve().parent
URL = ("https://github.com/astral-sh/python-build-standalone/releases/download/20261215/"
       "cpython-3.13.18%2B20261215-x86_64-pc-windows-msvc-install_only_stripped.tar.gz")
DIGEST = "8eeb270d51cc9cd544cb6c314719f170b251859b61016ec7915494d016ef5932"
archive = Path("pywin.tar.gz")
if not archive.exists():
    urllib.request.urlretrieve(URL, archive)
if hashlib.sha256(archive.read_bytes()).hexdigest() != DIGEST:
    raise ValueError("Python archive checksum mismatch")
runtime = Path("runtime")
if runtime.exists() or Path("python").exists():
    raise ValueError("Use an empty build directory")
with tarfile.open(archive) as tar:
    tar.extractall(filter="data")
Path("python").rename(runtime)
site = runtime / "Lib/site-packages"
for directory in (runtime / "Scripts", runtime / "include", runtime / "libs", site):
    shutil.rmtree(directory)
subprocess.run(["uv", "pip", "install", "--target", str(site), "--python-platform",
                "x86_64-pc-windows-msvc", "--python-version", "3.13", "--only-binary", ":all:",
                "--no-deps", "-r", str(HERE / "requirements-win.txt")], check=True)
for source in (HERE.parent / "emailbox.py", HERE.parent / "emailbox_attachments.py", HERE / "emailbox_settings.py"):
    shutil.copyfile(source, site / source.name)
Path("setup.nsi").write_text((HERE / "setup.nsi").read_text(encoding="utf-8"), encoding="utf-8-sig")
with open("remove.nsh", "w", encoding="utf-8-sig") as out:
    for entry in sorted(runtime.rglob("*"), reverse=True):
        command = "RMDir" if entry.is_dir() else "Delete"
        name = str(entry).replace("/", "\\").replace("$", "$$")
        print(f'{command} "$INSTDIR\\{name}"', file=out)
    print('RMDir "$INSTDIR\\runtime"', file=out)
subprocess.run([os.environ.get("MAKENSIS", "makensis"), "-V2" if os.name != "nt" else "/V2",
                "setup.nsi"], check=True)
