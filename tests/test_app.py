"""Tests for the Flask application."""

import unittest

from app import create_app


class AppTestCase(unittest.TestCase):

    def test_index_returns_ok(self):

        client = create_app().test_client()

        response = client.get("/")

        # Check HTTP response
        self.assertEqual(response.status_code, 200)

        # Check HTML content type
        self.assertIn(
            "text/html",
            response.content_type
        )

        # Check dashboard HTML
        self.assertIn(
            b"<html",
            response.data.lower()
        )


if __name__ == "__main__":
    unittest.main()