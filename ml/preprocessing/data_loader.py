import pandas as pd
import sys
from pathlib import Path

sys.stdout.reconfigure(errors="replace")

# Project paths
RAW_DATA_PATH = Path("dataset/raw")
PROCESSED_DATA_PATH = Path("dataset/processed")

PROCESSED_DATA_PATH.mkdir(parents=True, exist_ok=True)

# Use individual datasets only.
# phishing_email.csv is excluded because it appears to be
# an already-combined version of the six individual datasets.

DATASET_FILES = [
    "CEAS_08.csv",
    "Enron.csv",
    "Ling.csv",
    "Nazario.csv",
    "Nigerian_Fraud.csv",
    "SpamAssasin.csv"
]


def clean_text(value):

    if pd.isna(value):
        return ""

    text = str(value)

    # Remove unnecessary whitespace
    text = " ".join(text.split())

    return text.strip()


def standardize_dataset(file_path):

    print(f"\nProcessing: {file_path.name}")

    standardized_records = []

    for chunk in pd.read_csv(
        file_path,
        chunksize=10000,
        encoding="utf-8",
        encoding_errors="replace"
    ):

        for _, row in chunk.iterrows():

            # Extract email subject
            subject = clean_text(row.get("subject", ""))

            # Extract email body
            body = clean_text(row.get("body", ""))

            # Some datasets already contain combined email text
            combined_text = clean_text(
                row.get("text_combined", "")
            )

            if combined_text:
                email_text = combined_text
            else:
                email_text = " ".join(
                    part for part in [subject, body] if part
                )

            # Skip empty emails
            if not email_text:
                continue

            # Validate label
            label = pd.to_numeric(
                row.get("label"),
                errors="coerce"
            )

            if pd.isna(label) or label not in [0, 1]:
                continue

            # Standardized record
            record = {
                "email_text": email_text,
                "subject": subject,
                "sender": clean_text(row.get("sender", "")),
                "urls": clean_text(row.get("urls", "")),
                "label": int(label),
                "source": file_path.name
            }

            standardized_records.append(record)

    print("Valid records:", len(standardized_records))

    return standardized_records


def create_clean_dataset():

    print("\n========== DATASET CLEANING STARTED ==========\n")

    all_records = []

    # Process each individual dataset
    for filename in DATASET_FILES:

        file_path = RAW_DATA_PATH / filename

        if not file_path.exists():
            print("Dataset not found:", filename)
            continue

        records = standardize_dataset(file_path)

        all_records.extend(records)

    if not all_records:
        print("\nNo valid records found!")
        return

    # Convert records into DataFrame
    df = pd.DataFrame(all_records)

    print("\n========== INITIAL DATASET SUMMARY ==========")

    print("Total records:", len(df))

    # Check conflicting labels for identical email text
    conflicting_texts = (
        df.groupby("email_text")["label"]
        .nunique()
    )

    conflicting_texts = conflicting_texts[
        conflicting_texts > 1
    ]

    conflicting_count = len(conflicting_texts)

    print("Emails with conflicting labels:", conflicting_count)

    # Remove records whose identical text has conflicting labels
    if conflicting_count > 0:

        df = df[
            ~df["email_text"].isin(conflicting_texts.index)
        ].copy()

    # Remove duplicate emails
    before_duplicates = len(df)

    df = df.drop_duplicates(
        subset=["email_text"],
        keep="first"
    ).copy()

    duplicate_count = before_duplicates - len(df)

    print("Duplicate emails removed:", duplicate_count)

    # Reset index
    df = df.reset_index(drop=True)

    # Save cleaned dataset
    output_file = (
        PROCESSED_DATA_PATH / "cleaned_emails.csv"
    )

    df.to_csv(output_file, index=False, encoding="utf-8")

    print("\n========== FINAL DATASET SUMMARY ==========")

    print("Final records:", len(df))
    print("Total columns:", len(df.columns))

    print("\nColumns:")
    print(df.columns.tolist())

    print("\nClass distribution:")
    print(df["label"].value_counts().sort_index())

    print("\nSource distribution:")
    print(df["source"].value_counts())

    print("\nMissing values:")
    print(df.isnull().sum())

    print("\nSaved successfully!")
    print("Output file:", output_file)


if __name__ == "__main__":
    create_clean_dataset()