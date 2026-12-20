import re
from bs4 import BeautifulSoup

from email_analysis.text_analysis.analyzer import (
    detect_suspicious_keywords
)


def analyze_email_content(email_text):

    if not isinstance(email_text, str) or not email_text.strip():
        return {
            "status": "error",
            "message": "No email content provided."
        }

    # Detect whether the email contains HTML
    contains_html = bool(
        re.search(r"<[a-zA-Z][^>]*>", email_text)
    )

    # Extract readable text from HTML
    soup = BeautifulSoup(email_text, "html.parser")
    clean_text = soup.get_text(separator=" ")

    # Normalize whitespace
    clean_text = re.sub(r"\s+", " ", clean_text).strip()

    # Calculate email statistics
    words = re.findall(r"\b[\w'-]+\b", clean_text)

    word_count = len(words)
    character_count = len(clean_text)

    # Extract URLs without visiting them
    url_pattern = (
        r"(?i)\b(?:https?://|hxxps?://|www\.)"
        r"[^\s<>\"']+"
    )

    urls = re.findall(url_pattern, email_text)

    # Remove common trailing punctuation
    urls = [
        url.rstrip(".,!?;:)")
        for url in urls
    ]

    # Remove duplicate URLs
    urls = list(dict.fromkeys(urls))

    # Extract email addresses
    email_pattern = (
        r"\b[A-Za-z0-9._%+-]+"
        r"@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
    )

    email_addresses = list(
        dict.fromkeys(
            re.findall(email_pattern, email_text)
        )
    )

    # Perform suspicious keyword detection
    keyword_result = detect_suspicious_keywords(clean_text)

    # Prepare analysis result
    result = {
        "status": "success",

        "email_statistics": {
            "character_count": character_count,
            "word_count": word_count,
            "contains_html": contains_html
        },

        "url_analysis": {
            "total_urls": len(urls),
            "extracted_urls": urls
        },

        "email_address_analysis": {
            "total_email_addresses": len(email_addresses),
            "extracted_email_addresses": email_addresses
        },

        "keyword_analysis": {
            "total_matches": keyword_result["total_matches"],
            "detected_keywords": keyword_result["detected_keywords"],
            "categories": keyword_result["categories"]
        }
    }

    return result


# Test the email content analyzer
if __name__ == "__main__":

    test_email = """
    <html>
        <body>
            <h2>Important Account Notification</h2>

            <p>Dear Customer,</p>

            <p>
                Your account has been suspended.
                Verify your password immediately.
            </p>

            <p>
                Click the following link to update details:
                https://example.com/verify-account
            </p>

            <p>
                Contact support@example.com for assistance.
            </p>

            <p>Claim your free gift today!</p>
        </body>
    </html>
    """

    result = analyze_email_content(test_email)

    print("\n========== EMAIL CONTENT ANALYSIS ==========")

    if result["status"] == "success":

        print("\nEMAIL STATISTICS")

        for key, value in result["email_statistics"].items():
            print(f"{key}: {value}")

        print("\nURL ANALYSIS")

        print(
            "Total URLs:",
            result["url_analysis"]["total_urls"]
        )

        for url in result["url_analysis"]["extracted_urls"]:
            print("-", url)

        print("\nEMAIL ADDRESS ANALYSIS")

        print(
            "Total Email Addresses:",
            result["email_address_analysis"]["total_email_addresses"]
        )

        for address in result["email_address_analysis"]["extracted_email_addresses"]:
            print("-", address)

        print("\nKEYWORD ANALYSIS")

        print(
            "Total Matches:",
            result["keyword_analysis"]["total_matches"]
        )

        for category, keywords in result["keyword_analysis"]["categories"].items():

            print(f"\n{category}:")

            for keyword in keywords:
                print("-", keyword)

        print("\nEmail content analysis completed successfully!")

    else:
        print(result["message"])