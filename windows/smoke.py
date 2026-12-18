"""Exercise the installed Windows runtime on an ephemeral runner only."""
import runpy
import os
import sys
import tkinter
import tomllib
from pathlib import Path
from unittest.mock import patch

import emailbox
import emailbox_settings as settings

assert os.environ["GITHUB_ACTIONS"] == "true" and os.environ["CODEX_HOME"]
assert Path(emailbox.__file__).is_relative_to(Path(sys.executable).parent)
assert settings.CONFIG.parent == Path(os.environ["CODEX_HOME"])
assert not settings.CONFIG.exists()
with patch.object(tkinter.Tk, "mainloop", lambda self: self.destroy()):
    settings.main()
assert emailbox.vault().persist == 2
assert emailbox.vault().get_password(emailbox.SERVICE, "default") is None
with patch.object(emailbox, "inbox"), patch.object(emailbox, "smtp"):
    settings.bind("test@example.org", "FAKE", True, True)
assert emailbox.account() == ("test@example.org", "FAKE", True, True, emailbox.options())
config = tomllib.loads(settings.CONFIG.read_text(encoding="utf-8"))["mcp_servers"]["emailbox"]
tools_for = runpy.run_path(str(Path(__file__).with_name("handshake.py")))["tools_for"]
assert tools_for([config["command"], *config["args"]]) == {
    "read_email", "list_emails", "list_attachments", "download_attachments", "prepare_send", "prepare_delete", "confirm_action"}
print("GUI, credential roundtrip, config, MCP handshake and EOF passed")
