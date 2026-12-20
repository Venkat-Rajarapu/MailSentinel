"""Unit tests for the email parser."""

import unittest

from email_analysis.email_parser.parser import parse_eml


class EmailParserTestCase(unittest.TestCase):

    def test_parse_plain_text_email(self):

        raw_email = b"""\
From: security@example.com
To: user@example.com
Subject: Account Verification
Date: Fri, 11 Dec 2026 10:00:00 +0530
Content-Type: text/plain; charset="utf-8"

Your account is suspended.
Verify your password at https://example.com/login
"""

        result = parse_eml(raw_email)

        self.assertEqual(
            result["sender"], "security@example.com"
        )

        self.assertEqual(
            result["receiver"], "user@example.com"
        )

        self.assertEqual(
            result["subject"], "Account Verification"
        )

        self.assertIn(
            "Your account is suspended",
            result["body"]
        )

        self.assertEqual(result["total_urls"], 1)

        self.assertIn(
            "https://example.com/login",
            result["urls"]
        )

    def test_parse_html_email(self):

        raw_email = b"""\
From: test@example.com
To: user@example.com
Subject: HTML Email
Content-Type: text/html; charset="utf-8"

<html>
<body>
<h1>Security Alert</h1>
<p>Please verify your account.</p>
</body>
</html>
"""

        result = parse_eml(raw_email)

        self.assertIn(
            "Security Alert",
            result["body"]
        )

        self.assertIn(
            "verify your account",
            result["body"]
        )

    def test_invalid_email_input(self):

        with self.assertRaises(ValueError):
            parse_eml(b"")

    def test_non_bytes_input(self):

        with self.assertRaises(ValueError):
            parse_eml("This is not bytes")


if __name__ == "__main__":
    unittest.main()