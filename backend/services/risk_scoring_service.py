def calculate_risk_score(
    ml_prediction,
    url_analysis,
    keyword_analysis
):
    """
    Calculate an explainable email risk score.

    ML contribution:       Maximum 40 points
    URL contribution:      Maximum 35 points
    Keyword contribution:  Maximum 25 points

    Total maximum: 100 points
    """

    # -----------------------------------
    # 1. ML Prediction Analysis
    # -----------------------------------

    ml_score = 0
    ml_result = "Unknown"

    if isinstance(ml_prediction, dict):
        prediction = ml_prediction.get(
            "prediction",
            ml_prediction.get("label")
        )
    else:
        prediction = ml_prediction

    if prediction in (1, "1", "Suspicious Email"):
        ml_score = 40
        ml_result = "Suspicious Email"

    elif prediction in (0, "0", "Legitimate Email"):
        ml_score = 0
        ml_result = "Legitimate Email"

    # -----------------------------------
    # 2. URL Analysis
    # -----------------------------------

    url_score = 0
    suspicious_urls = []

    if isinstance(url_analysis, dict):
        url_analysis = [url_analysis]

    if isinstance(url_analysis, list):

        for url_result in url_analysis:

            if not isinstance(url_result, dict):
                continue

            current_score = url_result.get(
                "risk_score", 0
            )

            try:
                current_score = float(current_score)
            except (TypeError, ValueError):
                current_score = 0

            current_score = max(
                0,
                min(100, current_score)
            )

            # Keep the highest URL score
            url_score = max(
                url_score,
                current_score
            )

            if current_score >= 25:
                suspicious_urls.append(
                    url_result.get("url", "Unknown URL")
                )

    # Scale URL score to a maximum of 35 points
    url_contribution = round(
        url_score * 0.35,
        2
    )

    # -----------------------------------
    # 3. Keyword Analysis
    # -----------------------------------

    keyword_count = 0
    detected_keywords = []

    if isinstance(keyword_analysis, dict):

        detected_keywords = keyword_analysis.get(
            "detected_keywords", []
        )

        keyword_count = keyword_analysis.get(
            "total_matches",
            len(detected_keywords)
        )

    try:
        keyword_count = max(
            0,
            int(keyword_count)
        )
    except (TypeError, ValueError):
        keyword_count = 0

    # Five points per match, maximum 25
    keyword_score = min(
        keyword_count * 5,
        25
    )

    # -----------------------------------
    # 4. Calculate Final Risk Score
    # -----------------------------------

    total_score = round(
        ml_score + url_contribution + keyword_score,
        2
    )

    total_score = min(
        100,
        max(0, total_score)
    )

    # -----------------------------------
    # 5. Determine Risk Level
    # -----------------------------------

    if total_score >= 75:
        risk_level = "Critical"

    elif total_score >= 50:
        risk_level = "High"

    elif total_score >= 25:
        risk_level = "Medium"

    else:
        risk_level = "Low"

    # -----------------------------------
    # 6. Prepare Explanation
    # -----------------------------------

    explanations = []

    if ml_score > 0:
        explanations.append(
            "Machine learning model classified the email as suspicious."
        )

    if url_contribution > 0:
        explanations.append(
            f"Suspicious URL indicators contributed "
            f"{url_contribution} points."
        )

    if keyword_score > 0:
        explanations.append(
            f"{keyword_count} suspicious keyword matches contributed "
            f"{keyword_score} points."
        )

    if not explanations:
        explanations.append(
            "No suspicious indicators were identified by the supplied analysis results."
        )

    # -----------------------------------
    # 7. Return Final Result
    # -----------------------------------

    return {
        "risk_score": total_score,
        "risk_level": risk_level,

        "component_scores": {
            "ml_score": ml_score,
            "url_score": url_contribution,
            "keyword_score": keyword_score
        },

        "ml_prediction": ml_result,

        "suspicious_urls": suspicious_urls,

        "detected_keywords": detected_keywords,

        "explanations": explanations
    }


# -----------------------------------
# Test the Risk Scoring System
# -----------------------------------

if __name__ == "__main__":

    # Sample ML prediction
    ml_prediction = 1

    # Sample URL analysis results
    url_analysis = [
        {
            "url": "http://192.168.1.10/login",
            "risk_score": 35,
            "risk_level": "Medium"
        }
    ]

    # Sample keyword analysis results
    keyword_analysis = {
        "total_matches": 6,
        "detected_keywords": [
            "verify",
            "suspended",
            "password",
            "immediately",
            "free gift",
            "update details"
        ]
    }

    # Calculate final risk
    result = calculate_risk_score(
        ml_prediction,
        url_analysis,
        keyword_analysis
    )

    print("\n========== EMAIL RISK SCORING ==========")

    print("\nML Prediction:")
    print(result["ml_prediction"])

    print("\nComponent Scores:")

    for component, score in result["component_scores"].items():
        print(f"{component}: {score}")

    print("\nSuspicious URLs:")

    for url in result["suspicious_urls"]:
        print("-", url)

    print("\nDetected Keywords:")

    for keyword in result["detected_keywords"]:
        print("-", keyword)

    print("\nRisk Explanations:")

    for explanation in result["explanations"]:
        print("-", explanation)

    print("\nFinal Risk Score:")
    print(f'{result["risk_score"]}/100')

    print("\nRisk Level:")
    print(result["risk_level"])

    print("\nRisk scoring completed successfully!")