"""Unit tests for suspicious URL analysis."""

import unittest

from email_analysis.url_analysis.url_analyzer import analyze_url


class URLAnalysisTestCase(unittest.TestCase):

    def test_safe_https_url(self):

        result = analyze_url("https://example.com")

        self.assertEqual(result["risk_score"], 0)
        self.assertEqual(result["risk_level"], "Low")

    def test_ip_address_url(self):

        result = analyze_url("http://192.168.1.10/login")

        self.assertEqual(result["risk_score"], 35)
        self.assertEqual(result["risk_level"], "Medium")

    def test_shortened_url(self):

        result = analyze_url("https://bit.ly/abc123")

        self.assertEqual(result["risk_score"], 15)
        self.assertEqual(result["risk_level"], "Low")

    def test_invalid_url(self):

        result = analyze_url("invalid-url")

        self.assertEqual(result["risk_level"], "Unknown")
        self.assertEqual(result["risk_score"], 0)

    def test_empty_url(self):

        result = analyze_url("")

        self.assertEqual(result["risk_level"], "Unknown")
        self.assertEqual(result["risk_score"], 0)

    def test_suspicious_keyword_detection(self):

        result = analyze_url(
            "http://example.com/login/verify"
        )

        self.assertTrue(
            any("Suspicious keywords" in indicator
                for indicator in result["indicators"])
        )


if __name__ == "__main__":
    unittest.main()