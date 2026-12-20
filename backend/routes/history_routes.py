"""Routes for retrieving and managing email analysis history."""

import json
import logging

from flask import Blueprint, jsonify

from backend.database.db import get_db_connection


history_bp = Blueprint(
    "history",
    __name__,
    url_prefix="/api"
)


# --------------------------------------------------
# 1. GET ALL ANALYSIS HISTORY
# --------------------------------------------------

@history_bp.route("/history", methods=["GET"])
def get_all_history():

    connection = get_db_connection()

    try:
        records = connection.execute(
            """
            SELECT
                id,
                sender,
                receiver,
                subject,
                source,
                ml_prediction,
                url_risk_score,
                overall_risk_score,
                overall_risk_level,
                created_at
            FROM analysis_history
            ORDER BY id DESC
            """
        ).fetchall()

        history = [dict(record) for record in records]

        return jsonify({
            "status": "success",
            "total_records": len(history),
            "history": history
        }), 200

    except Exception:
        logging.exception(
            "Failed to retrieve analysis history"
        )

        return jsonify({
            "status": "error",
            "message": "Unable to retrieve analysis history."
        }), 500

    finally:
        connection.close()


# --------------------------------------------------
# 2. GET INDIVIDUAL ANALYSIS HISTORY
# --------------------------------------------------

@history_bp.route(
    "/history/<int:record_id>",
    methods=["GET"]
)
def get_history_by_id(record_id):

    connection = get_db_connection()

    try:
        record = connection.execute(
            """
            SELECT *
            FROM analysis_history
            WHERE id = ?
            """,
            (record_id,)
        ).fetchone()

        if record is None:

            return jsonify({
                "status": "error",
                "message": "Analysis history record not found."
            }), 404

        history_record = dict(record)

        history_record["analysis_result"] = json.loads(
            history_record["analysis_result"]
        )

        return jsonify({
            "status": "success",
            "history": history_record
        }), 200

    except Exception:
        logging.exception(
            "Failed to retrieve individual history record"
        )

        return jsonify({
            "status": "error",
            "message": "Unable to retrieve analysis history record."
        }), 500

    finally:
        connection.close()


# --------------------------------------------------
# 3. DELETE INDIVIDUAL ANALYSIS HISTORY
# --------------------------------------------------

@history_bp.route(
    "/history/<int:record_id>",
    methods=["DELETE"]
)
def delete_history(record_id):

    connection = get_db_connection()

    try:
        cursor = connection.execute(
            """
            DELETE FROM analysis_history
            WHERE id = ?
            """,
            (record_id,)
        )

        if cursor.rowcount == 0:

            return jsonify({
                "status": "error",
                "message": "Analysis history record not found."
            }), 404

        connection.commit()

        return jsonify({
            "status": "success",
            "message": "Analysis history record deleted successfully.",
            "deleted_record_id": record_id
        }), 200

    except Exception:
        connection.rollback()

        logging.exception(
            "Failed to delete analysis history record"
        )

        return jsonify({
            "status": "error",
            "message": "Unable to delete analysis history record."
        }), 500

    finally:
        connection.close()