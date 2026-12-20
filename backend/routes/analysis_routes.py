"""Routes for email analysis and EML file uploads."""

import logging

from flask import Blueprint, request, jsonify

from backend.services.analysis_service import analyze_email
from backend.services.history_service import save_analysis_history
from backend.utils.validators import validate_eml_upload
from email_analysis.email_parser.parser import parse_eml


analysis_bp = Blueprint(
    "analysis",
    __name__,
    url_prefix="/api"
)


# --------------------------------------------------
# 1. ANALYZE EMAIL TEXT
# --------------------------------------------------

@analysis_bp.route("/analyze", methods=["POST"])
def analyze_email_route():

    if not request.is_json:
        return jsonify({
            "status": "error",
            "message": "Request must contain JSON data."
        }), 400

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "status": "error",
            "message": "Invalid JSON request."
        }), 400

    email_text = data.get("email_text")

    if not isinstance(email_text, str) or not email_text.strip():
        return jsonify({
            "status": "error",
            "message": "Email content cannot be empty."
        }), 400

    try:
        # Analyze email content.
        result = analyze_email(email_text)

        # Save analysis result into SQLite.
        record_id = save_analysis_history(
            email_body=email_text,
            analysis_result=result,
            source="text"
        )

        # Include database record ID in API response.
        result["history_id"] = record_id

        return jsonify(result), 200

    except ValueError as error:
        return jsonify({
            "status": "error",
            "message": str(error)
        }), 400

    except Exception:
        logging.exception("Email analysis or database saving failed")

        return jsonify({
            "status": "error",
            "message": "An internal error occurred during email analysis."
        }), 500


# --------------------------------------------------
# 2. UPLOAD AND ANALYZE EML FILE
# --------------------------------------------------

@analysis_bp.route("/upload-eml", methods=["POST"])
def upload_eml_route():

    # Check whether a file was submitted.
    uploaded_file = request.files.get("file")

    is_valid, message = validate_eml_upload(uploaded_file)

    if not is_valid:
        return jsonify({
            "status": "error",
            "message": message
        }), 400

    try:
        # Read uploaded EML file.
        raw_email = uploaded_file.read()

        # Parse email headers, body and URLs.
        parsed_email = parse_eml(raw_email)

        email_body = parsed_email["body"]

        if not email_body.strip():
            return jsonify({
                "status": "error",
                "message": "The uploaded email does not contain readable text."
            }), 400

        # Analyze extracted email body.
        analysis_result = analyze_email(email_body)

        # Save analysis result and email metadata into SQLite.
        record_id = save_analysis_history(
            email_body=email_body,
            analysis_result=analysis_result,
            source="eml",
            sender=parsed_email.get("sender"),
            receiver=parsed_email.get("receiver"),
            subject=parsed_email.get("subject")
        )

        # Include database record ID in analysis response.
        analysis_result["history_id"] = record_id

        return jsonify({
            "status": "success",
            "message": "Email uploaded and analyzed successfully.",
            "parsed_email": parsed_email,
            "analysis": analysis_result
        }), 200

    except ValueError as error:
        return jsonify({
            "status": "error",
            "message": str(error)
        }), 400

    except Exception:
        logging.exception("EML upload analysis or database saving failed")

        return jsonify({
            "status": "error",
            "message": "An internal error occurred while processing the EML file."
        }), 500