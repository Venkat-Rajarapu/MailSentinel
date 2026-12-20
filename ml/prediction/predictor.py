import re
import html
import joblib
import numpy as np

from pathlib import Path
from bs4 import BeautifulSoup


# ==========================================
# PROJECT PATHS
# ==========================================

BASE_DIR = Path(__file__).resolve().parents[2]

MODEL_DIR = BASE_DIR / "models"

VECTORIZER_PATH = MODEL_DIR / "tfidf_vectorizer.pkl"
MODEL_PATH = MODEL_DIR / "best_model.pkl"


# ==========================================
# LOAD TRAINED MODEL
# ==========================================

print("\nLoading trained model...")

vectorizer = joblib.load(VECTORIZER_PATH)

model = joblib.load(MODEL_PATH)

print("TF-IDF Vectorizer loaded!")
print("Linear SVM model loaded!")


# ==========================================
# EMAIL TEXT PREPROCESSING
# ==========================================

def preprocess_email(email_text):

    if not isinstance(email_text, str):
        raise ValueError("Email content must be a string.")

    if not email_text.strip():
        raise ValueError("Email content cannot be empty.")

    # Decode HTML entities
    text = html.unescape(email_text)

    # Remove HTML tags
    text = BeautifulSoup(
        text,
        "html.parser"
    ).get_text(separator=" ")

    # Replace URLs
    text = re.sub(
        r"https?://\S+|www\.\S+",
        "URLTOKEN",
        text,
        flags=re.IGNORECASE
    )

    # Replace email addresses
    text = re.sub(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
        "EMAILTOKEN",
        text
    )

    # Convert to lowercase
    text = text.lower()

    # Keep alphabetic characters and whitespace
    text = re.sub(
        r"[^a-z\s]",
        " ",
        text
    )

    # Remove extra whitespace
    text = re.sub(
        r"\s+",
        " ",
        text
    ).strip()

    if not text:
        raise ValueError(
            "Email contains no usable text after preprocessing."
        )

    return text


# ==========================================
# EMAIL PREDICTION
# ==========================================

def predict_email(email_text):

    # Preprocess input
    cleaned_text = preprocess_email(email_text)

    # Convert text into TF-IDF features
    features = vectorizer.transform([cleaned_text])

    # Predict email class
    prediction = int(model.predict(features)[0])

    # Get Linear SVM decision score
    decision_score = float(
        model.decision_function(features)[0]
    )

    # Interpret prediction
    if prediction == 1:

        result = "Suspicious Email"

    else:

        result = "Legitimate Email"

    return {
        "prediction": prediction,
        "result": result,
        "decision_score": decision_score,
        "cleaned_text": cleaned_text
    }


# ==========================================
# TESTING
# ==========================================

if __name__ == "__main__":

    print("\n========== EMAIL PREDICTION SYSTEM ==========\n")

    sample_email = """
    Congratulations! You have won a free gift.

    Click here immediately to claim your reward.

    Visit http://example.com to claim your prize.
    """

    try:

        result = predict_email(sample_email)

        print("Original Email:")
        print(sample_email)

        print("\nPrediction Result:")
        print(result["result"])

        print("\nPrediction Label:")
        print(result["prediction"])

        print("\nSVM Decision Score:")
        print(result["decision_score"])

        print("\nPreprocessed Email:")
        print(result["cleaned_text"])

    except ValueError as error:

        print("Prediction Error:", error)

    print("\n========== PREDICTION COMPLETED ==========\n")