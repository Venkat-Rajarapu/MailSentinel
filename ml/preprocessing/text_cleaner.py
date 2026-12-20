import re
import html
import pandas as pd

from pathlib import Path
from bs4 import BeautifulSoup


INPUT_FILE = Path("dataset/processed/cleaned_emails.csv")

OUTPUT_FILE = Path(
    "dataset/processed/preprocessed_emails.csv"
)


def remove_html_tags(text):

    text = BeautifulSoup(
        text,
        "html.parser"
    ).get_text(separator=" ")

    return text


def replace_urls(text):

    url_pattern = r"https?://\S+|www\.\S+"

    text = re.sub(
        url_pattern,
        " URLTOKEN ",
        text
    )

    return text


def replace_email_addresses(text):

    email_pattern = r"\b[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}\b"

    text = re.sub(
        email_pattern,
        " EMAILTOKEN ",
        text
    )

    return text


def clean_text(text):

    if pd.isna(text):
        return ""

    text = str(text)

    # Decode HTML entities
    text = html.unescape(text)

    # Remove HTML tags
    text = remove_html_tags(text)

    # Replace URLs
    text = replace_urls(text)

    # Replace email addresses
    text = replace_email_addresses(text)

    # Convert text to lowercase
    text = text.lower()

    # Keep alphabetic characters and special tokens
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
    )

    return text.strip()


def preprocess_dataset():

    print("\n========== NLP PREPROCESSING STARTED ==========\n")

    if not INPUT_FILE.exists():

        print("Input dataset not found!")
        return

    # Read cleaned dataset
    df = pd.read_csv(INPUT_FILE)

    print("Original records:", len(df))

    # Apply text preprocessing
    df["cleaned_text"] = df["email_text"].apply(
        clean_text
    )

    # Remove empty processed text
    df = df[
        df["cleaned_text"].str.strip() != ""
    ].copy()

    # Reset index
    df = df.reset_index(drop=True)

    # Save preprocessed dataset
    df.to_csv(
        OUTPUT_FILE,
        index=False,
        encoding="utf-8"
    )

    print("\n========== PREPROCESSING RESULTS ==========")

    print("Final records:", len(df))

    print("\nTotal columns:", len(df.columns))

    print("\nClass distribution:")

    print(
        df["label"].value_counts().sort_index()
    )

    print("\nMissing values:")

    print(df.isnull().sum())

    print("\nOriginal email sample:")

    print(df["email_text"].iloc[0][:300])

    print("\nPreprocessed email sample:")

    print(df["cleaned_text"].iloc[0][:300])

    print("\nSaved successfully!")

    print("Output file:", OUTPUT_FILE)


if __name__ == "__main__":

    preprocess_dataset()