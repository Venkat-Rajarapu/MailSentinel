import re
from urllib.parse import urlsplit


# ==========================================
# URL PATTERNS
# ==========================================

URL_PATTERN = re.compile(
    r"""
    (?:
        https?://
        |
        hxxps?://
        |
        www\.
    )
    [^\s<>"']+
    """,
    re.IGNORECASE | re.VERBOSE
)


# ==========================================
# DEFANGED URL NORMALIZATION
# ==========================================

def normalize_url(url):

    url = url.strip()

    # Convert defanged protocols
    url = re.sub(
        r"^hxxps://",
        "https://",
        url,
        flags=re.IGNORECASE
    )

    url = re.sub(
        r"^hxxp://",
        "http://",
        url,
        flags=re.IGNORECASE
    )

    # Convert defanged dots
    url = re.sub(
        r"\[\.\]|\(\.\)|\{\.\}",
        ".",
        url
    )

    return url


# ==========================================
# EXTRACT URLS
# ==========================================

def extract_urls(email_text):

    if not isinstance(email_text, str):
        return []

    matches = URL_PATTERN.findall(email_text)

    extracted_urls = []

    for url in matches:

        # Remove common trailing punctuation
        url = url.rstrip(".,;:!?)]}")

        normalized_url = normalize_url(url)

        if normalized_url not in extracted_urls:
            extracted_urls.append(normalized_url)

    return extracted_urls


# ==========================================
# URL EXTRACTION TEST
# ==========================================

if __name__ == "__main__":

    sample_email = """
    Dear User,

    Your account requires verification.

    Visit https://example.com/login

    Alternative link: www.example.org

    Suspicious link: hxxp://secure-login[.]example.net

    Thank you.
    """

    print("\n========== URL EXTRACTION ==========\n")

    urls = extract_urls(sample_email)

    print("Total URLs found:", len(urls))

    for index, url in enumerate(urls, start=1):

        print(f"{index}. {url}")

    print("\nURL extraction completed successfully!")