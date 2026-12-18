"""Read MIME attachments without opening them or accepting caller-supplied paths."""
import base64
import hashlib
import os
from pathlib import Path
import re
import unicodedata

MAX_MESSAGE = 50 * 1024 * 1024
MAX_FILES = 100
SAFE_EXTENSIONS = set("pdf doc docx xls xlsx ppt pptx csv txt rtf jpg jpeg png gif webp heic tif tiff bmp zip 7z rar gz tar mp3 wav m4a mp4 mov eml xml json dwg dxf".split())


def safe_name(value, index):
    name = unicodedata.normalize("NFC", value or "")
    name = re.split(r"[/\\]", name)[-1]
    name = "".join("_" if unicodedata.category(c).startswith("C") or c in '<>:"|?*' else c for c in name)
    name = name.strip(" .") or f"attachment-{index}.bin"
    if re.fullmatch(r"con|prn|aux|nul|com[0-9¹²³]|lpt[0-9¹²³]", name.split(".")[0].strip(), re.I):
        name = "_" + name
    ext = Path(name).suffix
    if ext[1:].lower() not in SAFE_EXTENSIONS:
        name += ".download"
        ext = ".download"
    stem = name[:-len(ext)].encode()[:160].decode("utf-8", "ignore")
    return stem + ext


def parts(msg):
    if msg.get_content_type() == "message/rfc822":
        yield msg
    elif msg.is_multipart():
        for child in msg.iter_parts():
            yield from parts(child)
    elif msg.is_attachment() or msg.get_filename():
        yield msg


def collect(msg):
    result = []
    for index, part in enumerate(parts(msg), 1):
        if index > MAX_FILES:
            raise ValueError("too many files")
        filename = part.get_filename()
        if part.get_content_type() == "message/rfc822":
            payload = part.get_payload(0).as_bytes()
            filename = filename or f"message-{index}.eml"
        elif str(part.get("Content-Transfer-Encoding", "")).lower().strip() == "base64":
            payload = base64.b64decode("".join(part.get_payload().split()), validate=True)
        else:
            payload = part.get_payload(decode=True)
        if not isinstance(payload, bytes):
            raise ValueError("invalid MIME payload")
        info = dict(id=index, filename=safe_name(filename, index), size_bytes=len(payload),
                    content_type=part.get_content_type(), inline=part.get_content_disposition() == "inline")
        result.append((info, payload))
    return result


def save(name, data):
    folder = Path.home() / "Downloads" / "Emailbox"
    if folder.is_symlink() or getattr(folder, "is_junction", lambda: False)():
        raise OSError("linked destination")
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    for n in range(1000):
        path = folder / name
        if n:
            path = folder / f"{path.stem} ({n}){path.suffix}"
        try:
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0), 0o600)
        except FileExistsError:
            continue
        try:
            with os.fdopen(fd, "wb") as out:
                out.write(data)
        except Exception:
            path.unlink(missing_ok=True)
            raise
        return dict(path=str(path), sha256=hashlib.sha256(data).hexdigest())
    raise FileExistsError("too many collisions")
