import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from windows import emailbox_settings as settings


class SettingsTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "config.toml"
        self.exe = Path(r"C:\用户\My Name\python.exe")

    def test_register_and_remove(self):
        raw = b'[mcp_servers.demo]\r\ncommand = "demo"\r\n'
        self.path.write_bytes(raw)
        settings.save_config(self.path, settings.config_change(self.path, self.exe))
        self.assertTrue(self.path.read_bytes().startswith(raw))
        self.assertIsNone(settings.config_change(self.path, self.exe))
        settings.save_config(self.path, settings.config_change(self.path, self.exe, True))
        self.assertEqual(self.path.read_bytes(), raw)

    def test_do_not_overwrite(self):
        change = settings.config_change(self.path, self.exe)
        self.path.write_bytes(b'[mcp_servers.emailbox]\ncommand="custom"\n')
        with self.assertRaises(ValueError):
            settings.save_config(self.path, change)
        for remove in (True, False):
            with self.assertRaises(ValueError):
                settings.config_change(self.path, self.exe, remove)

    @patch.object(settings.emailbox, "vault")
    @patch.object(settings.emailbox, "inbox")
    @patch.object(settings.emailbox, "smtp")
    def test_bind(self, smtp, inbox, vault):
        with patch.object(settings, "CONFIG", self.path):
            settings.bind("test@example.org", "DUMMY_SECRET", False, False)
            smtp.assert_not_called()
            self.assertNotIn("DUMMY_SECRET", self.path.read_text(encoding="utf-8"))
            self.assertNotIn("test@example.org", self.path.read_text(encoding="utf-8"))
            settings.bind("test@example.org", "DUMMY_SECRET", True, True)
            smtp.assert_called_once()
            smtp.return_value.__enter__.return_value.send_message.assert_not_called()
            settings.disconnect()
            self.assertNotIn("emailbox", self.path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
