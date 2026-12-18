import tempfile
import unittest
from email.message import EmailMessage
from pathlib import Path
from unittest.mock import patch

import emailbox as mail
import emailbox_attachments as files


class MailTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(mail, "account", return_value=("a", "b", False, False, mail.options())))
        self.client = self.enterContext(patch.object(mail, "inbox")).return_value.__enter__.return_value
        self.client.response.return_value = ("UIDVALIDITY", [b"9"])
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(Path, "home", return_value=self.home))

    def message(self, data):
        self.client.uid.return_value = ("OK", [(b"", data)])

    def test_batch_download(self):
        msg = EmailMessage()
        msg.set_content("订单")
        data = b"PDF\x00" * 600000
        for payload in (data, b"second"):
            msg.add_attachment(payload, maintype="application", subtype="pdf", filename="../客户报价.pdf")
        self.message(msg.as_bytes())
        self.assertIn("订单", mail.read_email("9:2")["body"])
        items = mail.list_attachments("9:2")["attachments"]
        self.assertEqual(items[0]["size_bytes"], len(data))
        self.assertFalse((self.home / "Downloads").exists())
        self.assertIn("error", mail.download_attachments("9:2", [1, 3]))
        self.assertFalse((self.home / "Downloads").exists())
        result = mail.download_attachments("9:2", [1, 2])
        paths = [Path(i["path"]) for i in result["saved"]]
        self.assertEqual(paths[0], self.home / "Downloads/Emailbox/客户报价.pdf")
        self.assertEqual(paths[1].name, "客户报价 (1).pdf")
        self.assertEqual(paths[0].read_bytes(), data)
        self.assertEqual(paths[1].read_bytes(), b"second")
        self.assertIn("BODY.PEEK", self.client.uid.call_args.args[2])

    def test_limits(self):
        self.assertIn("error", mail.download_attachments("9:2", []))
        self.assertIn("error", mail.download_attachments("9:2", [1, 1]))
        self.assertIn("error", mail.list_attachments("8:2"))
        self.client.uid.assert_not_called()
        self.message(b"12345")
        with self.assertRaises(OverflowError):
            mail.fetch(self.client, "2", limit=4)

    def test_safety(self):
        self.assertEqual(files.safe_name(r"C:\folder\CON.pdf", 1), "_CON.pdf")
        self.assertTrue(files.safe_name("a.exe", 1).endswith(".download"))
        self.assertNotIn("\u202e", files.safe_name("a\u202e.pdf", 1))
        self.assertFalse(files.safe_name(".hidden", 1).startswith("."))

    def test_long_text(self):
        self.message(b"Subject: X\r\n\r\n" + b"x" * 50001)
        first = mail.read_email("9:2")
        self.assertEqual(len(first["body"]), 50000)
        self.assertEqual(mail.read_email("9:2", first["next_offset"])["body"], "x")
        self.assertFalse(mail.read_email("9:2", max_chars=100000)["truncated"])
        self.assertIn("error", mail.read_email("9:2", -1))

    def test_paging(self):
        def uid(cmd, ids, spec):
            if cmd == "SEARCH":
                return "OK", [b" ".join(str(n).encode() for n in range(1, 122))]
            self.assertIn("BODY.PEEK", spec)
            rows = []
            for n in reversed(ids.split(b",")):
                rows.extend([(b"1 (BODY[HEADER] {15}", b"Subject: " + n + b"\r\n\r\n"), b" UID " + n + b")"])
            return "OK", rows
        self.client.uid.side_effect = uid
        self.assertEqual(mail.list_emails()["scanned"], 50)
        first = mail.list_emails(limit=100)
        self.assertEqual(first["emails"][0]["subject"], "121")
        self.assertEqual(first["next_before_id"], "9:22")
        last = mail.list_emails(before_id=first["next_before_id"])
        self.assertEqual(last["scanned"], 21)
        self.assertIsNone(last["next_before_id"])
        self.assertEqual(mail.list_emails(keyword="absent")["next_before_id"], "9:72")
        self.assertIn("error", mail.list_emails(501))
        self.assertIn("error", mail.list_emails(before_id="8:22"))
