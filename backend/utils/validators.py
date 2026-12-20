"""Input and upload validation."""


ALLOWED_EMAIL_EXTENSIONS = {".eml"}


def validate_email_text(email_text):
    """Validate email text input."""

    if not isinstance(email_text, str):
        return False, "Email content must be text."

    if not email_text.strip():
        return False, "Email content cannot be empty."

    return True, "Valid email content."


def validate_eml_upload(uploaded_file):
    """Validate an uploaded EML file."""

    if uploaded_file is None:
        return False, "No file was uploaded."

    filename = getattr(uploaded_file, "filename", "")

    if not filename:
        return False, "Filename is missing."

    extension = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

    if extension not in ALLOWED_EMAIL_EXTENSIONS:
        return False, "Only .eml files are allowed."

    if not hasattr(uploaded_file, "read"):
        return False, "Invalid uploaded file."

    try:
        content = uploaded_file.read(1)
        uploaded_file.seek(0)
    except Exception:
        return False, "Unable to read uploaded file."

    if not content:
        return False, "Uploaded file is empty."

    return True, "Valid EML file."