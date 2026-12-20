"""Extract headers, body and links from email files."""

from email import policy
from email.parser import BytesParser

from bs4 import BeautifulSoup

from email_analysis.url_analysis.url_extractor import extract_urls


def parse_eml(raw_email):
    """
    Parse an EML email from bytes.

    Extracts:
    - Sender
    - Receiver
    - Subject
    - Date
    - Email body
    - URLs
    """

    if not isinstance(raw_email, bytes) or not raw_email:
        raise ValueError("Invalid or empty email file.")

    try:
        message = BytesParser(policy=policy.default).parsebytes(raw_email)
    except Exception as error:
        raise ValueError("Unable to parse the email file.") from error

    sender = message.get("From", "")
    receiver = message.get("To", "")
    subject = message.get("Subject", "")
    date = message.get("Date", "")

    plain_body = []
    html_body = []

    if message.is_multipart():
        for part in message.walk():

            if part.is_multipart():
                continue

            if part.get_content_disposition() == "attachment":
                continue

            content_type = part.get_content_type()

            if content_type == "text/plain":
                try:
                    plain_body.append(part.get_content())
                except Exception:
                    continue

            elif content_type == "text/html":
                try:
                    html_body.append(part.get_content())
                except Exception:
                    continue

    else:
        content_type = message.get_content_type()

        try:
            content = message.get_content()
        except Exception:
            content = ""

        if content_type == "text/plain":
            plain_body.append(content)

        elif content_type == "text/html":
            html_body.append(content)

    # Prefer plain text when available.
    if plain_body:
        body = "\n".join(plain_body)

    elif html_body:
        soup = BeautifulSoup("\n".join(html_body), "html.parser")
        body = soup.get_text(separator=" ", strip=True)

    else:
        body = ""

    extracted_urls = extract_urls(body)

    return {
        "sender": str(sender),
        "receiver": str(receiver),
        "subject": str(subject),
        "date": str(date),
        "body": body.strip(),
        "urls": extracted_urls,
        "total_urls": len(extracted_urls)
    }