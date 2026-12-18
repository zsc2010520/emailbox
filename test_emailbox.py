from windows.handshake import tools_for
import sys
import unittest
from unittest.mock import patch

import emailbox as mail


class Tests(unittest.TestCase):
    @patch("emailbox.imaplib.IMAP4_SSL")
    @patch("emailbox.account", return_value=("test@example.com", "fake", False, False, mail.options()))
    def test_read(self, account, connect):
        c = connect.return_value.__enter__.return_value
        c.select.return_value = ("OK", [])
        c.response.return_value = ("UIDVALIDITY", [b"11"])
        c.uid.side_effect = [("OK", [b"8"]), ("OK", [(b"", b"Subject: Hello\r\n\r\n")]),
                             ("OK", [(b"", b"Subject: Hello\r\n\r\nWorld")])]
        self.assertEqual(mail.list_emails(keyword="hello")["emails"][0]["id"], "11:8")
        self.assertEqual(mail.read_email("11:8")["body"], "World")
        self.assertIn("error", mail.read_email("10:8"))
        self.assertIn("error", mail.read_email("11:1:*"))
        c.select.assert_called_with("INBOX", readonly=True)
        self.assertEqual(c.uid.call_count, 3)
        for call in c.uid.call_args_list[1:]:
            self.assertIn("BODY.PEEK", call.args[2])

    @patch("emailbox.smtp")
    @patch("emailbox.account", return_value=("test@example.com", "fake", True, False, mail.options()))
    def test_batch(self, account, smtp):
        targets = ["a@example.org", "b@example.org"]
        preview = mail.prepare_send(targets, "报价", "你好")
        smtp.assert_not_called()
        self.assertIn("error", mail.confirm_action("invalid"))
        result = mail.confirm_action(preview["ticket"])
        self.assertEqual(result["accepted"], targets)
        self.assertIn("error", mail.confirm_action(preview["ticket"]))
        calls = smtp.return_value.__enter__.return_value.send_message.call_args_list
        self.assertEqual(len(calls), 2)
        for item, target in zip(calls, targets):
            self.assertEqual(item.kwargs["to_addrs"], [target])
            self.assertEqual(item.args[0]["To"], target)

    @patch("emailbox.smtp")
    @patch("emailbox.account", return_value=("test@example.com", "fake", True, False, mail.options()))
    def test_invalid_or_expired(self, account, smtp):
        def preview():
            return mail.prepare_send(["a@example.org"], "Hi", "test")["ticket"]
        for targets in [[], ["a@example.org"] * 2, ["a@example.org\nBcc: b@example.org"]]:
            self.assertIn("error", mail.prepare_send(targets, "Hi", "test"))
        first, second = preview(), preview()
        self.assertIn("error", mail.confirm_action(first))
        with patch("emailbox.time.monotonic", return_value=float("inf")):
            self.assertIn("error", mail.confirm_action(second))
        third = preview()
        account.return_value = ("other@example.com", "fake", True, False, mail.options())
        self.assertIn("error", mail.confirm_action(third))
        smtp.assert_not_called()

    @patch("emailbox.smtp")
    @patch("emailbox.account", return_value=("test@example.com", "fake", True, False, mail.options()))
    def test_partial(self, account, smtp):
        targets = [x + "@example.org" for x in "abcd"]
        smtp.return_value.__enter__.return_value.send_message.side_effect = [
            None, mail.smtplib.SMTPRecipientsRefused({}), TimeoutError()]
        result = mail.confirm_action(mail.prepare_send(targets, "Hi", "test")["ticket"])
        for key, item in zip(["accepted", "rejected", "unknown", "not_attempted"], targets):
            self.assertEqual(result[key], [item])

    @patch("emailbox.inbox")
    @patch("emailbox.account", return_value=("test@example.com", "fake", False, True, mail.options()))
    def test_trash(self, account, inbox):
        c = inbox.return_value.__enter__.return_value
        c.response.return_value = ("UIDVALIDITY", [b"11"])
        c.capabilities = ("MOVE",)
        c.list.return_value = ("OK", [b'(\\Trash) "/" "Deleted Items"'])
        c.uid.side_effect = [("OK", [(b"", b"Subject: Hi\r\n\r\n")]), ("OK", [b"8"]), ("OK", [])]
        preview = mail.prepare_delete("11:8")
        self.assertEqual(c.uid.call_count, 1)
        self.assertIn("status", mail.confirm_action(preview["ticket"]))
        c.uid.assert_called_with("MOVE", "8", b'"Deleted Items"')
        c.list.return_value = ("OK", [])
        self.assertIn("error", mail.move_to_trash("user", "fake", "11:8"))
        self.assertEqual(c.uid.call_count, 3)

    def test_stdio_and_eof(self):
        for enabled in [True, False]:
            code = f"import emailbox as m; m.account=lambda: ('a','b',{enabled},{enabled},m.options(dict(images={enabled}))); m.serve()"
            tools = tools_for([sys.executable, "-c", code])
            expected = {"read_email", "list_emails", "list_attachments", "download_attachments"}
            if enabled:
                expected.update({"load_remote_images", "prepare_send", "prepare_delete", "confirm_action"})
            self.assertEqual(tools, expected)


if __name__ == "__main__":
    unittest.main()
