"""Application configuration."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


class Config:
    # Flask security
    SECRET_KEY = os.environ.get(
        "SECRET_KEY",
        "dev-only-change-me"
    )

    DEBUG = os.environ.get("FLASK_DEBUG", "0") == "1"

    # Database configuration
    DATABASE_PATH = Path(
        os.environ.get(
            "DATABASE_PATH",
            str(BASE_DIR / "backend" / "database" / "phishing.db")
        )
    )

    # Application directories
    DATASET_DIR = BASE_DIR / "dataset"
    MODEL_DIR = BASE_DIR / "models"
    REPORT_DIR = BASE_DIR / "reports"

    # Upload configuration
    MAX_CONTENT_LENGTH = 2 * 1024 * 1024  # 2 MB