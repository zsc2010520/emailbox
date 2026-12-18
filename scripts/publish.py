"""Publish the two current installers to an orphan branch without touching main."""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile

from bump import FILES, next_version, version


def git(*args, data=None, env=None):
    return subprocess.run(["git", *args], input=data, env=env, stdout=subprocess.PIPE,
                          check=True).stdout.decode().strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("windows", type=Path)
    parser.add_argument("macos", type=Path)
    parser.add_argument("--push", action="store_true", help="replace origin/latest")
    args = parser.parse_args()
    files = {"Emailbox-Setup-x64.exe": args.windows.read_bytes(),
             "Emailbox-macOS-arm64.dmg": args.macos.read_bytes()}
    if not files["Emailbox-Setup-x64.exe"].startswith(b"MZ") or files["Emailbox-macOS-arm64.dmg"][-512:-508] != b"koly":
        parser.error("Expected Windows EXE and UDIF disk image")
    sums = "".join(f"{hashlib.sha256(body).hexdigest()}  {name}\n" for name, body in files.items())
    print(sums, end="", flush=True)
    files["SHA256SUMS.txt"] = sums.encode()
    if not args.push:
        return

    ref = "refs/heads/latest"
    remote = git("remote", "get-url", "--push", "origin")
    if remote.removesuffix(".git") not in ("https://github.com/zsc2010520/emailbox", "git@github.com:zsc2010520/emailbox"):
        parser.error("Unexpected repository")
    head = git("rev-parse", "HEAD")
    refs = {line.split()[1]: line.split()[0] for line in git("ls-remote", "--heads", "origin").splitlines()}
    if head != refs.get("refs/heads/main") or git("status", "--porcelain"):
        parser.error("Publish from a clean checkout of origin/main")
    old = refs.get(ref, "")
    if old:
        git("fetch", "--no-tags", "origin", ref)
        if git("rev-parse", "FETCH_HEAD") != old or set(git("ls-tree", "--name-only", old).splitlines()) != set(files):
            parser.error("Unexpected files or concurrent publication on latest")
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(tmp) / "index"))
        for name, body in files.items():
            blob = git("hash-object", "-w", "--stdin", data=body)
            git("update-index", "--add", "--cacheinfo", f"100644,{blob},{name}", env=env)
        tree = git("write-tree", env=env)
    if old and git("rev-parse", old + "^{tree}") == tree:
        print("Already published")
        return
    current = version(git("show", f"{head}:{FILES[0]}"))
    if old:
        source = git("log", "-1", "--format=%s", old).removeprefix("Emailbox installers from ")
        previous = version(git("show", f"{source}:{FILES[0]}"))
        if current != next_version(previous):
            parser.error(f"Expected {next_version(previous)}, got {current}. Run scripts/bump.py before building.")
    if (args.windows.name != f"Emailbox-Setup-{current}-x64.exe" or
            args.macos.name not in {f"Emailbox-{current}-macOS-arm64-{kind}.dmg" for kind in ("local", "signed")}):
        parser.error(f"Use versioned build outputs for {current}")
    commit = git("commit-tree", tree, "-m", f"Emailbox installers from {head}")
    git("push", "--no-follow-tags", f"--force-with-lease={ref}:{old}", "origin", f"{commit}:{ref}")
    print(commit)


if __name__ == "__main__":
    main()
