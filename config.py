"""Application configuration."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


class Config:
    # Set the SECRET_KEY environment variable outside local development.
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-change-me")
    DEBUG = os.environ.get("FLASK_DEBUG", "0") == "1"

    DATABASE_PATH = BASE_DIR / "backend" / "database" / "phishing.db"
    DATASET_DIR = BASE_DIR / "dataset"
    MODEL_DIR = BASE_DIR / "models"
    REPORT_DIR = BASE_DIR / "reports"

    MAX_CONTENT_LENGTH = 2 * 1024 * 1024  # 2 MB upload limit
