"""Coordinates all email analysis modules."""

from ml.prediction.predictor import predict_email

from email_analysis.url_analysis.url_extractor import extract_urls
from email_analysis.url_analysis.url_analyzer import analyze_url

from email_analysis.text_analysis.email_content_analyzer import (
    analyze_email_content
)

from backend.services.risk_scoring_service import (
    calculate_risk_score
)


def analyze_email(email_text):
    """
    Perform complete email analysis.

    Steps:
    1. ML prediction
    2. Email content analysis
    3. URL extraction and analysis
    4. Suspicious keyword detection
    5. Risk scoring
    """

    if not isinstance(email_text, str) or not email_text.strip():
        raise ValueError("Email content cannot be empty.")

    # --------------------------------
    # 1. Machine Learning Prediction
    # --------------------------------

    ml_result = predict_email(email_text)

    # --------------------------------
    # 2. Email Content Analysis
    # --------------------------------

    content_result = analyze_email_content(email_text)

    if content_result.get("status") != "success":
        raise ValueError("Email content analysis failed.")

    # --------------------------------
    # 3. URL Extraction
    # --------------------------------

    extracted_urls = extract_urls(email_text)

    # --------------------------------
    # 4. Suspicious URL Analysis
    # --------------------------------

    url_results = []

    for url in extracted_urls:

        result = analyze_url(url)

        url_results.append(result)

    # --------------------------------
    # 5. Keyword Analysis
    # --------------------------------

    keyword_result = content_result["keyword_analysis"]

    # --------------------------------
    # 6. Calculate Risk Score
    # --------------------------------

    risk_result = calculate_risk_score(
        ml_prediction=ml_result,
        url_analysis=url_results,
        keyword_analysis=keyword_result
    )

    # --------------------------------
    # 7. Prepare Complete Result
    # --------------------------------

    return {
        "status": "success",

        "machine_learning": ml_result,

        "email_content_analysis": content_result,

        "url_analysis": {
            "total_urls": len(url_results),
            "results": url_results
        },

        "keyword_analysis": keyword_result,

        "risk_assessment": risk_result
    }