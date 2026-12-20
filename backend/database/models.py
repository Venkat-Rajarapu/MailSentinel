"""Database table definitions and analysis record operations."""

import json


def create_tables(connection):
    """Create the email analysis history table."""

    connection.execute("""
        CREATE TABLE IF NOT EXISTS analysis_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sender TEXT,
            receiver TEXT,
            subject TEXT,
            email_body TEXT NOT NULL,
            source TEXT NOT NULL,
            ml_prediction TEXT,
            url_risk_score REAL,
            overall_risk_score REAL,
            overall_risk_level TEXT,
            analysis_result TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    connection.commit()


def insert_analysis(connection, record):
    """Insert an email analysis record."""

    cursor = connection.execute("""
        INSERT INTO analysis_history (
            sender,
            receiver,
            subject,
            email_body,
            source,
            ml_prediction,
            url_risk_score,
            overall_risk_score,
            overall_risk_level,
            analysis_result
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        record.get("sender"),
        record.get("receiver"),
        record.get("subject"),
        record["email_body"],
        record["source"],
        record.get("ml_prediction"),
        record.get("url_risk_score"),
        record.get("overall_risk_score"),
        record.get("overall_risk_level"),
        json.dumps(record["analysis_result"])
    ))

    connection.commit()

    return cursor.lastrowid