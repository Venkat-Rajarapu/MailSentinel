import re
import ipaddress

from urllib.parse import urlsplit


# ==========================================
# SUSPICIOUS KEYWORDS
# ==========================================

SUSPICIOUS_KEYWORDS = [
    "login",
    "verify",
    "verification",
    "account",
    "password",
    "banking",
    "secure",
    "update",
    "confirm",
    "signin",
    "wallet",
    "payment",
    "credential",
    "suspended",
    "unlock"
]


# ==========================================
# URL SHORTENING SERVICES
# ==========================================

SHORTENING_SERVICES = [
    "bit.ly",
    "tinyurl.com",
    "t.co",
    "goo.gl",
    "ow.ly",
    "is.gd",
    "buff.ly",
    "cutt.ly"
]


# ==========================================
# ANALYZE URL
# ==========================================

def analyze_url(url):

    indicators = []

    if not isinstance(url, str) or not url.strip():

        return {
            "url": url,
            "risk_level": "Unknown",
            "risk_score": 0,
            "indicators": ["Invalid URL"]
        }

    url = url.strip()

    # Add scheme if missing
    if url.startswith("www."):

        url = "http://" + url

    if not re.match(r"^https?://", url, re.IGNORECASE):

        return {
            "url": url,
            "risk_level": "Unknown",
            "risk_score": 0,
            "indicators": ["Unsupported URL format"]
        }

    try:

        parsed = urlsplit(url)

        hostname = parsed.hostname

        if not hostname:

            raise ValueError("Missing hostname")

    except ValueError:

        return {
            "url": url,
            "risk_level": "Unknown",
            "risk_score": 0,
            "indicators": ["Invalid URL structure"]
        }

    # ======================================
    # CHECK 1: IP ADDRESS
    # ======================================

    try:

        ipaddress.ip_address(hostname)

        indicators.append(
            "URL uses an IP address instead of a domain"
        )

    except ValueError:

        pass

    # ======================================
    # CHECK 2: URL SHORTENER
    # ======================================

    if hostname.lower() in SHORTENING_SERVICES:

        indicators.append(
            "URL uses a known shortening service"
        )

    # ======================================
    # CHECK 3: URL LENGTH
    # ======================================

    if len(url) > 100:

        indicators.append(
            "Unusually long URL"
        )

    # ======================================
    # CHECK 4: SUSPICIOUS KEYWORDS
    # ======================================

    lower_url = url.lower()

    found_keywords = [
        keyword
        for keyword in SUSPICIOUS_KEYWORDS
        if keyword in lower_url
    ]

    if found_keywords:

        indicators.append(
            "Suspicious keywords: "
            + ", ".join(found_keywords)
        )

    # ======================================
    # CHECK 5: EXCESSIVE SUBDOMAINS
    # ======================================

    subdomain_count = max(
        0,
        len(hostname.split(".")) - 2
    )

    if subdomain_count >= 3:

        indicators.append(
            "Excessive number of subdomains"
        )

    # ======================================
    # CHECK 6: URL USER INFORMATION
    # ======================================

    if parsed.username is not None or parsed.password is not None:

        indicators.append(
            "URL contains user information before hostname"
        )

    # ======================================
    # CHECK 7: HTTPS
    # ======================================

    if parsed.scheme.lower() != "https":

        indicators.append(
            "URL does not use HTTPS"
        )

    # ======================================
    # CALCULATE HEURISTIC SCORE
    # ======================================

    weights = {
        "URL uses an IP address instead of a domain": 25,
        "URL uses a known shortening service": 15,
        "Unusually long URL": 10,
        "Excessive number of subdomains": 15,
        "URL contains user information before hostname": 25,
        "URL does not use HTTPS": 5
    }

    score = sum(
        weights.get(indicator, 0)
        for indicator in indicators
    )

    if found_keywords:

        score += min(len(found_keywords) * 5, 15)

    score = min(score, 100)

    # ======================================
    # RISK CLASSIFICATION
    # ======================================

    if score >= 50:

        risk_level = "High"

    elif score >= 25:

        risk_level = "Medium"

    else:

        risk_level = "Low"

    return {
        "url": url,
        "risk_level": risk_level,
        "risk_score": score,
        "indicators": indicators
    }


# ==========================================
# TESTING
# ==========================================

if __name__ == "__main__":

    test_urls = [

        "https://example.com",

        "http://192.168.1.10/login",

        "https://bit.ly/abc123",

        "http://secure-login.example.com/verify-account",

        "http://user:password@example.com/login"
    ]

    print("\n========== SUSPICIOUS URL ANALYSIS ==========\n")

    for url in test_urls:

        result = analyze_url(url)

        print("URL:", result["url"])

        print("Risk Level:", result["risk_level"])

        print("Risk Score:", result["risk_score"])

        print("Indicators:")

        if result["indicators"]:

            for indicator in result["indicators"]:

                print("-", indicator)

        else:

            print("- No suspicious indicators detected")

        print("-" * 55)

    print("\nURL analysis completed successfully!")