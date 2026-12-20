"""Unit tests for the ML prediction pipeline."""

import unittest

from ml.prediction.predictor import (
    preprocess_email,
    predict_email
)


class PredictionTestCase(unittest.TestCase):

    def test_preprocess_email(self):

        email = """
        Congratulations! Visit https://example.com
        Contact admin@example.com
        """

        result = preprocess_email(email)

        self.assertIn("urltoken", result)
        self.assertIn("emailtoken", result)
        self.assertEqual(result, result.lower())

    def test_empty_email(self):

        with self.assertRaises(ValueError):
            preprocess_email("")

    def test_invalid_email_type(self):

        with self.assertRaises(ValueError):
            preprocess_email(12345)

    def test_prediction_output_structure(self):

        email = """
        Your account has been suspended.
        Verify your password immediately.
        """

        result = predict_email(email)

        self.assertIn("prediction", result)
        self.assertIn("result", result)
        self.assertIn("decision_score", result)
        self.assertIn("cleaned_text", result)

        self.assertIn(result["prediction"], [0, 1])

        self.assertIn(
            result["result"],
            ["Suspicious Email", "Legitimate Email"]
        )

        self.assertIsInstance(
            result["decision_score"], float
        )

        self.assertIsInstance(
            result["cleaned_text"], str
        )


if __name__ == "__main__":
    unittest.main()