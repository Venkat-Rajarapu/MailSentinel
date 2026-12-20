"""Service for saving email analysis history."""

from backend.database.db import get_db_connection
from backend.database.models import insert_analysis


def save_analysis_history(
    email_body,
    analysis_result,
    source,
    sender=None,
    receiver=None,
    subject=None
):
    """Save a completed email analysis into SQLite."""

    machine_learning = analysis_result.get(
        "machine_learning", {}
    )

    url_analysis = analysis_result.get(
        "url_analysis", {}
    )

    risk_assessment = analysis_result.get(
        "risk_assessment", {}
    )

    url_results = url_analysis.get("results", [])

    highest_url_score = max(
        (
            item.get("risk_score", 0)
            for item in url_results
        ),
        default=0
    )

    record = {
        "sender": sender,
        "receiver": receiver,
        "subject": subject,
        "email_body": email_body,
        "source": source,
        "ml_prediction": machine_learning.get("result"),
        "url_risk_score": highest_url_score,
        "overall_risk_score": risk_assessment.get("risk_score", 0),
        "overall_risk_level": risk_assessment.get("risk_level"),
        "analysis_result": analysis_result
    }

    connection = get_db_connection()

    try:
        record_id = insert_analysis(connection, record)
        return record_id

    finally:
        connection.close()