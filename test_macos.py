import json
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest.mock import patch

import emailbox
from macos import bridge
from windows import emailbox_settings as settings


class MacTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.config = Path(folder.name) / "config.toml"
        self.config.write_text('[mcp_servers.other]\ncommand="ok"\n')
        self.original = self.config.read_bytes()
        self.exe = "/Applications/Emailbox.app/Contents/Resources/EmailboxMCP/EmailboxMCP"
        self.enterContext(patch.multiple(settings, CONFIG=self.config, START="", END="", ARGS=[], EXE=None))
        with patch.object(sys, "executable", self.exe):
            bridge.configure()
        self.vault = self.enterContext(patch.object(emailbox, "vault")).return_value
        self.inbox = self.enterContext(patch.object(emailbox, "inbox"))
        self.smtp = self.enterContext(patch.object(emailbox, "smtp"))
        self.secret = None
        self.vault.get_password.side_effect = lambda *args: self.secret
        self.vault.set_password.side_effect = lambda *args: setattr(self, "secret", args[-1])
        self.vault.delete_password.side_effect = lambda *args: setattr(self, "secret", None)
        self.request = dict(op="save", user="user@example.org", password="PRIVATE",
                            send=True, delete=False, cfg=dict(images=True, smtp_port=587, smtp_tls="STARTTLS"))

    def test_settings(self):
        self.assertEqual(bridge.handle({"op": "status"}), {})
        reply = bridge.handle(self.request)
        self.assertNotIn("PRIVATE", json.dumps(reply))
        self.assertEqual(reply["cfg"]["smtp_port"], 587)
        self.assertTrue(reply["cfg"]["images"])
        self.smtp.return_value.__enter__.return_value.send_message.assert_not_called()
        entry = tomllib.loads(self.config.read_text())["mcp_servers"]["emailbox"]
        self.assertEqual(entry["command"], self.exe)
        self.assertEqual(entry["args"], [])
        self.assertEqual(entry["tools"]["confirm_action"]["approval_mode"], "prompt")
        self.assertNotIn("PRIVATE", self.config.read_text())
        bridge.handle(dict(self.request, password="", send=False))
        bridge.handle({"op": "disconnect"})
        self.assertIsNone(self.secret)
        self.assertEqual(self.original, self.config.read_bytes())

    def test_password_not_forwarded(self):
        bridge.handle(self.request)
        self.inbox.reset_mock()
        with self.assertRaises(ValueError):
            bridge.handle(dict(self.request, password="", cfg={"imap_host": "another.example.org"}))
        self.inbox.assert_not_called()

    def test_config_failure_rolls_back(self):
        with patch.object(settings, "save_config", side_effect=OSError):
            with self.assertRaises(OSError):
                bridge.handle(self.request)
        self.assertIsNone(self.secret)
        self.assertEqual(self.original, self.config.read_bytes())

    def test_manual_config(self):
        self.config.write_text('[mcp_servers.emailbox]\ncommand="manual"\n')
        with self.assertRaises(ValueError):
            bridge.handle(self.request)
        self.inbox.assert_not_called()
        self.assertIsNone(self.secret)
