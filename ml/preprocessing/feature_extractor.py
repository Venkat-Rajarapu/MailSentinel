import pandas as pd
import joblib

from pathlib import Path
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer


INPUT_FILE = Path("dataset/processed/preprocessed_emails.csv")

OUTPUT_DIR = Path("dataset/processed/features")
MODEL_DIR = Path("models")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
MODEL_DIR.mkdir(parents=True, exist_ok=True)


def extract_features():

    print("\n========== TF-IDF FEATURE EXTRACTION ==========\n")

    if not INPUT_FILE.exists():
        print("Preprocessed dataset not found!")
        return

    # Load dataset
    df = pd.read_csv(INPUT_FILE)

    # Handle optional metadata fields
    df = df.fillna({
        "subject": "",
        "sender": "",
        "urls": ""
    })

    # Separate features and labels
    X = df["cleaned_text"]
    y = df["label"]

    print("Total records:", len(df))

    # Split dataset
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.20,
        random_state=42,
        stratify=y
    )

    print("\nTraining records:", len(X_train))
    print("Testing records:", len(X_test))

    # Initialize TF-IDF
    vectorizer = TfidfVectorizer(
        max_features=10000,
        ngram_range=(1, 2),
        min_df=2,
        max_df=0.95,
        sublinear_tf=True
    )

    # Fit only on training data
    X_train_tfidf = vectorizer.fit_transform(X_train)

    # Transform testing data
    X_test_tfidf = vectorizer.transform(X_test)

    print("\nTraining feature shape:", X_train_tfidf.shape)
    print("Testing feature shape:", X_test_tfidf.shape)

    # Save vectorizer
    joblib.dump(
        vectorizer,
        MODEL_DIR / "tfidf_vectorizer.pkl"
    )

    # Save feature matrices and labels
    joblib.dump(
        X_train_tfidf,
        OUTPUT_DIR / "X_train.pkl"
    )

    joblib.dump(
        X_test_tfidf,
        OUTPUT_DIR / "X_test.pkl"
    )

    joblib.dump(
        y_train,
        OUTPUT_DIR / "y_train.pkl"
    )

    joblib.dump(
        y_test,
        OUTPUT_DIR / "y_test.pkl"
    )

    print("\nTF-IDF feature extraction completed!")

    print("\nSaved files:")
    print("models/tfidf_vectorizer.pkl")
    print("dataset/processed/features/X_train.pkl")
    print("dataset/processed/features/X_test.pkl")
    print("dataset/processed/features/y_train.pkl")
    print("dataset/processed/features/y_test.pkl")


if __name__ == "__main__":
    extract_features()