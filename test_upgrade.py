import io
import json
import unittest
from email.message import EmailMessage
from unittest.mock import patch, MagicMock

import emailbox as m
from windows import emailbox_settings as settings


class Upgrade(unittest.TestCase):
    def test_html(self):
        msg = EmailMessage()
        msg.set_content("   ")
        msg.add_alternative('<head><style>ignore</style></head><p>登录提醒 &amp; 日期</p>'
                            '<table><tr><td>设备</td><td>Windows</td></tr></table>'
                            '<script>alert(1)</script><img src="https://example.org/a.png">',
                            subtype="html", charset="gb18030")
        with patch("socket.getaddrinfo") as dns:
            body, sources = m.content(msg)
            dns.assert_not_called()
        self.assertEqual(body, "登录提醒 & 日期\n设备 Windows")
        self.assertEqual(sources, ["https://example.org/a.png"])
        msg.get_payload(0).set_content("plain")
        self.assertEqual(m.content(msg)[0].strip(), "plain")

    @patch("emailbox.vault")
    def test_upgrade(self, vault):
        vault.return_value.get_password.return_value = json.dumps(["a@example.com", "fake", True, False])
        self.assertEqual(m.account()[4], m.DEFAULTS)
        with patch("emailbox.inbox") as inbox:
            with self.assertRaises(ValueError):
                settings.bind("a@example.com", "", True, False, {"smtp_host": "other.example.org"})
            inbox.assert_not_called()
        with patch("emailbox.download_image") as fetch:
            m.load_remote_images("1:1")
            fetch.assert_not_called()

    @patch("emailbox.smtplib.SMTP")
    def test_starttls(self, smtp):
        c = smtp.return_value.__enter__.return_value
        c.starttls.side_effect = m.smtplib.SMTPNotSupportedError("TLS unavailable")
        with self.assertRaises(m.smtplib.SMTPNotSupportedError):
            with m.smtp("test", "fake", {"smtp_host": "mail.example.org", "smtp_port": "587",
                                         "smtp_tls": "STARTTLS"}):
                pass
        smtp.assert_called_once_with("mail.example.org", 587, timeout=20)
        c.login.assert_not_called()
        with self.assertRaises(ValueError):
            m.options({"imap_port": 65536})

    @patch("socket.create_connection")
    def test_local_blocked(self, connect):
        for url in ("http://example.org", "https://127.0.0.1/x", "https://192.168.1.1",
                    "https://169.254.169.254", "https://example.org:8888/a"):
            with self.assertRaises(ValueError):
                m.download_image(url)
        connect.assert_not_called()

    @patch("socket.getaddrinfo", return_value=[(0, 0, 0, "", ("1.1.1.1", 443))])
    @patch("socket.create_connection")
    @patch("ssl.create_default_context")
    @patch("http.client.HTTPSConnection")
    def test_image(self, client, tls, connect, dns):
        from PIL import Image
        buf = io.BytesIO()
        Image.new("RGB", (64, 64)).save(buf, format="PNG")
        response = client.return_value.getresponse.return_value
        response.headers.get_content_type.return_value = "image/png"
        response.status = 200
        response.read1.side_effect = [buf.getvalue(), b""]
        self.assertTrue(m.download_image("https://example.org/a").startswith("/9j"))
        response.status = 302
        with self.assertRaises(ValueError):
            m.download_image("https://example.org/b")

    def test_expiry(self):
        token = m.stage("send", "a", m.options(), {})["ticket"]
        m.expire(token)
        self.assertIsNone(m._pending)
