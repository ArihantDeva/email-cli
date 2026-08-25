"""Unit tests for email_cli helpers (stdlib unittest, offline — no network/auth)."""
import unittest

import email_cli


class TestDec(unittest.TestCase):
    def test_plain_ascii(self):
        self.assertEqual(email_cli.dec("Hello"), "Hello")

    def test_encoded_words(self):
        self.assertEqual(email_cli.dec("=?utf-8?B?SGVsbG8gV29ybGQ=?="), "Hello World")

    def test_encoded_non_ascii(self):
        self.assertEqual(email_cli.dec("=?utf-8?B?SsO8cmdlbg==?="), "Jürgen")

    def test_none_and_empty(self):
        self.assertEqual(email_cli.dec(None), "")
        self.assertEqual(email_cli.dec(""), "")

    def test_garbage_is_returned_as_is(self):
        self.assertEqual(email_cli.dec("=?bad charset?X?y"), "=?bad charset?X?y")


class TestSinceArg(unittest.TestCase):
    def test_formats_to_imap_date(self):
        self.assertEqual(email_cli.since_arg("2026-08-01"), "01-Aug-2026")

    def test_invalid_date_raises(self):
        with self.assertRaises(ValueError):
            email_cli.since_arg("2026-13-45")


class TestFmtDate(unittest.TestCase):
    def test_valid_date(self):
        d = email_cli.fmt_date("Mon, 03 Aug 2026 12:00:00 +0000")
        self.assertTrue(d.startswith("2026-08-03T"), d)
        self.assertTrue(d.endswith("-04:00") or d.endswith("-05:00"), d)  # local tz

    def test_missing_date(self):
        self.assertEqual(email_cli.fmt_date(None), "")

    def test_garbage_date(self):
        self.assertEqual(email_cli.fmt_date("not a date"), "not a date")


class TestJobRe(unittest.TestCase):
    def test_matches_subject_keywords(self):
        self.assertTrue(email_cli.JOB_RE.search("Interview invitation"))
        self.assertTrue(email_cli.JOB_RE.search("Goldman Sachs offer"))

    def test_matches_from_keywords(self):
        self.assertTrue(email_cli.JOB_RE.search("Workday notifications"))

    def test_no_match(self):
        self.assertFalse(email_cli.JOB_RE.search("Dinner plans Saturday"))
        self.assertFalse(email_cli.JOB_RE.search(""))


class TestBodyText(unittest.TestCase):
    def _msg(self, **kw):
        from email.mime.text import MIMEText
        return MIMEText(kw.pop("body", "hello"), **kw)

    def test_plain_body(self):
        self.assertEqual(email_cli.body_text(self._msg(body="hello world")), "hello world")

    def test_empty_payload_returns_empty(self):
        from email.message import Message
        self.assertEqual(email_cli.body_text(Message()), "")

    def test_skips_html_picks_plain(self):
        from email.mime.multipart import MIMEMultipart
        from email.mime.text import MIMEText
        m = MIMEMultipart()
        m.attach(MIMEText("<b>hi</b>", "html"))
        m.attach(MIMEText("plain part", "plain"))
        self.assertEqual(email_cli.body_text(m), "plain part")

    def test_base64_encoded_payload_decodes(self):
        self.assertEqual(email_cli.body_text(self._msg(body="héllo wörld")), "héllo wörld")


if __name__ == "__main__":
    unittest.main()
