import re


# Suspicious keywords organized by category
SUSPICIOUS_KEYWORDS = {

    "Account Security": [
        "verify account",
        "account suspended",
        "account locked",
        "account closure",
        "verify",
        "verification",
        "suspended",
        "unauthorized access"
    ],

    "Credentials": [
        "password",
        "login",
        "sign in",
        "credentials",
        "reset password",
        "confirm password"
    ],

    "Financial": [
        "bank account",
        "credit card",
        "debit card",
        "payment",
        "refund",
        "transaction",
        "billing information"
    ],

    "Urgency": [
        "immediately",
        "urgent",
        "action required",
        "act now",
        "within 24 hours",
        "limited time",
        "final warning"
    ],

    "Rewards and Offers": [
        "you have won",
        "congratulations",
        "free gift",
        "claim your reward",
        "prize",
        "lottery",
        "cash reward"
    ],

    "Personal Information": [
        "confirm identity",
        "update details",
        "personal information",
        "social security number",
        "identity verification",
        "sensitive information"
    ]
}


def detect_suspicious_keywords(email_text):

    if not isinstance(email_text, str) or not email_text.strip():
        return {
            "total_matches": 0,
            "detected_keywords": [],
            "categories": {},
            "message": "No email content provided."
        }

    # Convert email text to lowercase
    text = email_text.lower()

    detected_keywords = []
    categories = {}

    # Check keywords category by category
    for category, keywords in SUSPICIOUS_KEYWORDS.items():

        matched_keywords = []

        for keyword in keywords:

            # Match complete words or phrases
            pattern = r"(?<!\w)" + re.escape(keyword) + r"(?!\w)"

            if re.search(pattern, text):

                matched_keywords.append(keyword)
                detected_keywords.append(keyword)

        if matched_keywords:
            categories[category] = matched_keywords

    return {
        "total_matches": len(detected_keywords),
        "detected_keywords": detected_keywords,
        "categories": categories,
        "message": (
            "Suspicious keywords detected."
            if detected_keywords
            else "No suspicious keywords detected."
        )
    }


# Test the keyword detection module
if __name__ == "__main__":

    test_email = """
    Dear Customer,

    Your account has been suspended due to unusual activity.

    Verify your password immediately to avoid permanent account closure.

    Click here to update details and claim your free gift.

    Thank you.
    """

    result = detect_suspicious_keywords(test_email)

    print("\n========== SUSPICIOUS KEYWORD DETECTION ==========")

    print("\nTotal Matches:", result["total_matches"])

    print("\nDetected Keywords:")

    for keyword in result["detected_keywords"]:
        print("-", keyword)

    print("\nCategory-wise Detection:")

    for category, keywords in result["categories"].items():

        print(f"\n{category}:")

        for keyword in keywords:
            print("-", keyword)

    print("\nMessage:", result["message"])

    print("\nKeyword detection completed successfully!")