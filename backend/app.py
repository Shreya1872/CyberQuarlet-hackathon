
from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
from pathlib import Path
from datetime import datetime
from collections import Counter
import os
import json
import difflib

from dotenv import load_dotenv

# Load environment variables BEFORE importing project modules
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

PRIVATE_KEY_PASSWORD = os.getenv("PRIVATE_KEY_PASSWORD")

# Project modules
from database import get_connection, create_tables
from paper_generator import load_questions, generate_one_paper
from generate_pdf import generate_pdfs
from verify_keys import verify_all_papers

create_tables()

import os
from dotenv import load_dotenv

load_dotenv()

PRIVATE_KEY_PASSWORD = os.getenv("PRIVATE_KEY_PASSWORD")


# =====================================================
# INITIALIZATION
# =====================================================

app = Flask(__name__)
CORS(app)

BASE_DIR = Path(__file__).resolve().parent

DATASET_DIR = BASE_DIR / "data.py"
DATASET_FILE = DATASET_DIR / "questions.csv"

PAPER_DIR = BASE_DIR / "generated_papers"
PDF_DIR = PAPER_DIR / "pdf"

KEYS_DIR = BASE_DIR / "keys"

AUDIT_FILE = BASE_DIR / "audit_log.json"

TOTAL_CENTRES = 500
START_CENTRE = 101
END_CENTRE = 600
QUESTIONS_PER_PAPER = 90

# Initialize database
create_tables()


# =====================================================
# AUDIT LOG
# =====================================================

def write_audit(event, details=None):

    record = {
        "event": event,
        "time": datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        ),
        "details": details or {}
    }

    try:

        logs = []

        if AUDIT_FILE.exists():
            with open(AUDIT_FILE, "r", encoding="utf-8") as f:
                logs = json.load(f)

        if not isinstance(logs, list):
            logs = []

        logs.append(record)

        with open(AUDIT_FILE, "w", encoding="utf-8") as f:
            json.dump(logs, f, indent=2)

    except Exception as e:
        app.logger.error("Audit error: %s", e)


def read_audit():

    try:
        if not AUDIT_FILE.exists():
            return []

        with open(AUDIT_FILE, "r", encoding="utf-8") as f:
            return json.load(f)

    except Exception:
        return []


# =====================================================
# HOME
# =====================================================

@app.route("/", methods=["GET"])
def home():

    return jsonify({
        "ok": True,
        "project": "GHOST PAPER / CYBERQUARLET",
        "message": "Backend is running successfully",
        "status": "online",
        "port": 5001
    })


# =====================================================
# HEALTH CHECK
# =====================================================

@app.route("/health", methods=["GET"])
def health():

    try:
        df = load_questions()

        return jsonify({
            "ok": True,
            "connected": True,
            "dataset": "data.py/questions.csv",
            "question_count": len(df),
            "topics": int(df["topic"].nunique())
        })

    except Exception as e:

        return jsonify({
            "ok": False,
            "connected": False,
            "error": str(e)
        }), 500


# =====================================================
# DASHBOARD STATUS
# =====================================================

@app.route("/api/status", methods=["GET"])
def dashboard_status():

    try:

        df = load_questions()

        question_count = len(df)

        topic_count = int(df["topic"].nunique())

        paper_files = list(
            PAPER_DIR.glob("centre_*_paper.csv")
        )

        pdf_files = list(
            PDF_DIR.glob("*Question_Paper.pdf")
        ) if PDF_DIR.exists() else []

        conn = get_connection()

        try:
            result = conn.execute(
                "SELECT COUNT(*) FROM trustee_approvals"
            ).fetchone()

            approvals = int(result[0]) if result else 0

        except Exception:
            approvals = 0

        finally:
            conn.close()

        return jsonify({

            "ok": True,

            "connected": True,

            "questions_loaded": question_count,

            "dataset_questions": question_count,

            "topic_count": topic_count,

            "paper_count": len(paper_files),

            "generated_papers": len(paper_files),

            "actual_pdfs": len(pdf_files),

            "trustee_approvals": approvals,

            "total_centres": TOTAL_CENTRES

        })

    except Exception as e:

        app.logger.exception("Dashboard status error")

        return jsonify({
            "ok": False,
            "error": str(e)
        }), 500


# =====================================================
# GET QUESTIONS
# =====================================================

@app.route("/questions", methods=["GET"])
def get_questions():

    conn = get_connection()

    try:

        questions = conn.execute(
            "SELECT * FROM questions"
        ).fetchall()

        return jsonify([
            dict(q) for q in questions
        ])

    except Exception as e:

        return jsonify({
            "ok": False,
            "error": str(e)
        }), 500

    finally:
        conn.close()


# =====================================================
# ADD QUESTION
# =====================================================

@app.route("/questions", methods=["POST"])
def add_question():

    data = request.get_json(silent=True) or {}

    required = [
        "question_text",
        "topic",
        "difficulty",
        "setter_id"
    ]

    if not all(data.get(key) for key in required):

        return jsonify({
            "ok": False,
            "error": "All required fields must be provided."
        }), 400

    conn = get_connection()

    try:

        conn.execute(
            """
            INSERT INTO questions
            (
                question_text,
                topic,
                difficulty,
                setter_id
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                data["question_text"],
                data["topic"],
                data["difficulty"],
                data["setter_id"]
            )
        )

        conn.commit()

        write_audit("QUESTION_ADDED", {
            "topic": data["topic"],
            "setter_id": data["setter_id"]
        })

        return jsonify({
            "ok": True,
            "message": "Question added successfully."
        }), 201

    except Exception as e:

        conn.rollback()

        return jsonify({
            "ok": False,
            "error": str(e)
        }), 400

    finally:
        conn.close()


# =====================================================
# GENERATE ONE QUESTION PAPER
# =====================================================

@app.route("/api/generate", methods=["POST"])
def generate_paper_dashboard():

    data = request.get_json(silent=True) or {}

    paper_id = data.get(
        "paper_id",
        "PAPER-DEMO-01"
    )

    centre_id = data.get("centre_id", 101)

    try:

        centre_id = int(centre_id)

        if not START_CENTRE <= centre_id <= END_CENTRE:

            return jsonify({
                "ok": False,
                "error": "Centre ID must be between 101 and 600."
            }), 400

        # Load actual CSV dataset
        df = load_questions()

        # Generate paper using paper_generator.py
        paper = generate_one_paper(df, centre_id)

        if len(paper) != QUESTIONS_PER_PAPER:

            return jsonify({
                "ok": False,
                "error": "Generated paper does not contain 90 questions."
            }), 500

        output_file = (
            PAPER_DIR /
            f"centre_{centre_id}_paper.csv"
        )

        write_audit("PAPER_GENERATED", {
            "paper_id": paper_id,
            "centre_id": centre_id,
            "question_count": len(paper)
        })

        return jsonify({

            "ok": True,

            "paper_id": paper_id,

            "centre_id": centre_id,

            "question_count": len(paper),

            "topics": int(paper["topic"].nunique()),

            "paper_file": str(output_file),

            "message": "90-question paper generated successfully."

        })

    except Exception as e:

        app.logger.exception("Paper generation failed")

        return jsonify({
            "ok": False,
            "error": str(e)
        }), 500


# =====================================================
# GENERATE ALL 500 PAPERS
# =====================================================

@app.route("/api/generate-all", methods=["POST"])
def generate_all_papers():

    try:

        df = load_questions()

        generated = 0
        failed = []

        for centre_id in range(
            START_CENTRE,
            END_CENTRE + 1
        ):

            try:

                paper = generate_one_paper(
                    df,
                    centre_id
                )

                if len(paper) != 90:
                    raise ValueError(
                        "Paper does not contain 90 questions."
                    )

                generated += 1

            except Exception as e:

                failed.append({
                    "centre_id": centre_id,
                    "error": str(e)
                })

        write_audit("BULK_PAPER_GENERATION", {
            "generated": generated,
            "failed": len(failed)
        })

        return jsonify({

            "ok": len(failed) == 0,

            "total_centres": TOTAL_CENTRES,

            "generated": generated,

            "failed": len(failed),

            "failures": failed,

            "message": (
                "All 500 papers generated successfully."
                if not failed
                else "Some papers could not be generated."
            )

        }), 200 if not failed else 500

    except Exception as e:

        app.logger.exception("Bulk generation failed")

        return jsonify({
            "ok": False,
            "error": str(e)
        }), 500



# =========================================================
# TRUSTEE AUTHORIZATION
# =========================================================

TRUSTEE_PASSWORDS = {
    "T1": "trustee1",
    "T2": "trustee2",
    "T3": "trustee3",
    "T4": "trustee4",
    "T5": "trustee5"
}


@app.route("/api/approve", methods=["POST"])
def approve_trustee():

    data = request.get_json(silent=True) or {}

    trustee_id = str(data.get("trustee_id", "")).strip()
    password = str(data.get("password", "")).strip()

    # Convert "Trustee T1" into "T1"
    trustee_id = trustee_id.upper()

    if trustee_id.startswith("TRUSTEE "):
        trustee_id = trustee_id.replace("TRUSTEE ", "", 1).strip()

    # Validate trustee ID
    if trustee_id not in TRUSTEE_PASSWORDS:
        return jsonify({
            "ok": False,
            "error": "Invalid trustee ID."
        }), 401

    # Validate password
    if password != TRUSTEE_PASSWORDS[trustee_id]:
        return jsonify({
            "ok": False,
            "error": "Invalid trustee credentials."
        }), 401

    conn = get_connection()

    try:

        # Prevent duplicate approvals
        existing = conn.execute(
            """
            SELECT COUNT(*)
            FROM trustee_approvals
            WHERE trustee_id = ?
            """,
            (trustee_id,)
        ).fetchone()

        if existing[0] > 0:
            return jsonify({
                "ok": True,
                "message": "Trustee has already approved.",
                "trustee_id": trustee_id,
                "already_approved": True
            })

        # Save approval
        conn.execute(
            """
            INSERT INTO trustee_approvals
            (trustee_id, approved_at)
            VALUES (?, ?)
            """,
            (
                trustee_id,
                datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            )
        )

        conn.commit()

        # Record audit
        write_audit(
            "TRUSTEE_APPROVAL",
            {"trustee_id": trustee_id}
        )

        # Get approval count
        result = conn.execute(
            "SELECT COUNT(*) FROM trustee_approvals"
        ).fetchone()

        approval_count = result[0]

        return jsonify({
            "ok": True,
            "message": "Trustee approval successful!",
            "trustee_id": trustee_id,
            "approval_count": approval_count,
            "required_approvals": 3
        }), 200

    except Exception as e:

        conn.rollback()

        return jsonify({
            "ok": False,
            "error": str(e)
        }), 500

    finally:
        conn.close()

# =====================================================
# SECURE RELEASE
# =====================================================

@app.route("/api/release", methods=["POST"])
def secure_release():

    data = request.get_json(silent=True) or {}

    paper_id = data.get("paper_id")
    centre_id = data.get("centre_id")
    centre_password = data.get("centre_password")

    if not paper_id or not centre_id or not centre_password:

        return jsonify({
            "ok": False,
            "error": "Paper ID, centre ID and password are required."
        }), 400

    if centre_password != "centre-demo-pass":

        return jsonify({
            "ok": False,
            "error": "Invalid centre credentials."
        }), 401

    try:
        centre_id = int(centre_id)
    except (ValueError, TypeError):

        return jsonify({
            "ok": False,
            "error": "Invalid centre ID."
        }), 400

    if not START_CENTRE <= centre_id <= END_CENTRE:

        return jsonify({
            "ok": False,
            "error": "Centre ID must be between 101 and 600."
        }), 400

    paper_file = PAPER_DIR / f"centre_{centre_id}_paper.csv"

    if not paper_file.exists():

        return jsonify({
            "ok": False,
            "error": "Question paper has not been generated."
        }), 404

    token = os.urandom(32).hex()

    write_audit("SECURE_RELEASE", {
        "paper_id": paper_id,
        "centre_id": centre_id
    })

    return jsonify({
        "ok": True,
        "authorized": True,
        "paper_id": paper_id,
        "centre_id": centre_id,
        "token": token,
        "message": "Secure release authorization created."
    })


# =====================================================
# LEAK INTELLIGENCE
# =====================================================

def normalize_text(text):

    return " ".join(
        str(text).lower().strip().split()
    )


def similarity_score(text1, text2):

    return difflib.SequenceMatcher(
        None,
        normalize_text(text1),
        normalize_text(text2)
    ).ratio()


@app.route("/api/leak-check", methods=["POST"])
def leak_check():

    data = request.get_json(silent=True) or {}

    text = data.get("text", "").strip()

    if not text:

        return jsonify({
            "ok": False,
            "error": "Paste suspected leaked question text."
        }), 400

    conn = get_connection()

    try:

        rows = conn.execute(
            "SELECT * FROM questions"
        ).fetchall()

        matches = []

        for row in rows:

            row_data = dict(row)

            question = row_data.get(
                "question_text",
                ""
            )

            score = similarity_score(
                text,
                question
            )

            if score >= 0.30:

                matches.append({

                    "question_id": row_data.get("id"),

                    "matched_question": question,

                    "topic": row_data.get("topic"),

                    "difficulty": row_data.get("difficulty"),

                    "setter_id": row_data.get("setter_id"),

                    "similarity": round(score, 4),

                    "similarity_percentage": round(
                        score * 100, 2
                    )

                })

        matches.sort(
            key=lambda x: x["similarity"],
            reverse=True
        )

        matches = matches[:10]

        best_score = (
            matches[0]["similarity"]
            if matches else 0
        )

        if best_score >= 0.90:
            risk = "VERY HIGH"
        elif best_score >= 0.70:
            risk = "HIGH"
        elif best_score >= 0.50:
            risk = "MEDIUM"
        elif best_score >= 0.30:
            risk = "LOW"
        else:
            risk = "NO MATCH"

        write_audit("LEAK_ANALYSIS", {
            "match_ratio": round(best_score, 4),
            "matched_questions": len(matches)
        })

        return jsonify({

            "ok": True,

            "match_ratio": round(best_score, 4),

            "match_percentage": round(
                best_score * 100, 2
            ),

            "risk": risk,

            "matched_questions": len(matches),

            "matches": matches,

            "confidence_note": (
                "Similarity results are investigative leads "
                "and are not proof of a leak."
            )

        })

    except Exception as e:

        app.logger.exception("Leak check failed")

        return jsonify({
            "ok": False,
            "error": str(e)
        }), 500

    finally:
        conn.close()


# =====================================================
# AUDIT TRAIL
# =====================================================

@app.route("/api/audit", methods=["GET"])
def audit():

    return jsonify({
        "ok": True,
        "logs": read_audit()
    })


# =====================================================
# GENERATE AND DIGITALLY SIGN PDFS
# =====================================================

@app.route("/generate-paper", methods=["POST"])
@app.route("/api/generate-pdfs", methods=["POST"])
def generate_pdf_api():

    if not os.environ.get("PRIVATE_KEY_PASSWORD"):

        return jsonify({
            "ok": False,
            "error": "PRIVATE_KEY_PASSWORD is not configured."
        }), 500

    try:

        result = generate_pdfs()

        if not result:

            return jsonify({
                "ok": False,
                "error": "PDF generation failed."
            }), 500

        write_audit("PDF_GENERATED_AND_SIGNED")

        return jsonify({
            "ok": True,
            "message": "PDF generation and signing completed."
        })

    except Exception as e:

        app.logger.exception("PDF generation error")

        return jsonify({
            "ok": False,
            "error": str(e)
        }), 500



# =====================================================
# VERIFY DIGITALLY SIGNED PDFS
# =====================================================

@app.route("/verify-papers", methods=["GET"])
@app.route("/api/verify-pdfs", methods=["GET", "POST"])
def verify_papers_api():

    try:

        result = verify_all_papers()

        print("Verification result:", result)

        if not isinstance(result, dict):
            return jsonify({
                "ok": False,
                "success": False,
                "error": "Verification function returned no result."
            }), 500

        return jsonify({
            "ok": True,
            "success": result.get("success", False),
            "total": result.get("total", 0),
            "authentic": result.get("authentic", 0),
            "tampered": result.get("tampered", 0),
            "missing": result.get("missing", 0)
        }), 200

    except Exception as e:

        app.logger.exception("PDF verification failed")

        return jsonify({
            "ok": False,
            "success": False,
            "error": str(e)
        }), 500
# =====================================================
# DOWNLOAD QUESTION PAPER
# =====================================================

@app.route("/download/question-paper", methods=["GET"])
def download_question_paper():

    try:
        centre_id = int(
            request.args.get("centre_id", "101")
        )
    except ValueError:

        return jsonify({
            "ok": False,
            "error": "Invalid centre ID."
        }), 400

    if not START_CENTRE <= centre_id <= END_CENTRE:

        return jsonify({
            "ok": False,
            "error": "Centre ID must be between 101 and 600."
        }), 400

    file_path = (
        PDF_DIR /
        f"Centre_{centre_id}_Question_Paper.pdf"
    )

    if not file_path.exists():

        return jsonify({
            "ok": False,
            "error": "Question paper PDF not found."
        }), 404

    try:

        verification = verify_all_papers()

        if not isinstance(verification, dict) or not verification.get("success", False):

            return jsonify({
                "ok": False,
                "error": "PDF verification failed. Download blocked."
            }), 400

    except Exception as e:

        return jsonify({
            "ok": False,
            "error": str(e)
        }), 500

    write_audit("QUESTION_PAPER_DOWNLOADED", {
        "centre_id": centre_id
    })

    return send_file(
        file_path,
        as_attachment=True,
        download_name=f"Centre_{centre_id}_Question_Paper.pdf"
    )


# =====================================================
# DOWNLOAD ANSWER KEY
# =====================================================

@app.route("/download/answer-key", methods=["GET"])
def download_answer_key():

    try:
        centre_id = int(
            request.args.get("centre_id", "101")
        )
    except ValueError:

        return jsonify({
            "ok": False,
            "error": "Invalid centre ID."
        }), 400

    if not START_CENTRE <= centre_id <= END_CENTRE:

        return jsonify({
            "ok": False,
            "error": "Centre ID must be between 101 and 600."
        }), 400

    file_path = (
        PDF_DIR /
        f"Centre_{centre_id}_Answer_Key.pdf"
    )

    if not file_path.exists():

        return jsonify({
            "ok": False,
            "error": "Answer key PDF not found."
        }), 404

    try:
        verification = verify_all_papers()

        if not isinstance(verification, dict) or not verification.get("success", False):
            return jsonify({
                "ok": False,
                "error": "PDF verification failed. Download blocked."
            }), 400

    except Exception as e:

        return jsonify({
            "ok": False,
            "error": str(e)
        }), 500

    write_audit("ANSWER_KEY_DOWNLOADED", {
        "centre_id": centre_id
    })

    return send_file(
        file_path,
        as_attachment=True,
        download_name=f"Centre_{centre_id}_Answer_Key.pdf"
    )


# =====================================================
# ERROR HANDLERS
# =====================================================

@app.errorhandler(404)
def not_found(error):

    return jsonify({
        "ok": False,
        "error": "API endpoint not found."
    }), 404


@app.errorhandler(500)
def internal_error(error):

    return jsonify({
        "ok": False,
        "error": "Internal server error."
    }), 500


# =====================================================
# START SERVER
# =====================================================

if __name__ == "__main__":

    print("\n" + "=" * 55)
    print("       GHOST PAPER / CYBERQUARLET")
    print("=" * 55)

    print("Backend: http://127.0.0.1:5001")
    print("Health: http://127.0.0.1:5001/health")
    print("Status: http://127.0.0.1:5001/api/status")
    print("Questions: http://127.0.0.1:5001/questions")
    print("Leak Check: http://127.0.0.1:5001/api/leak-check")
    print("Audit: http://127.0.0.1:5001/api/audit")
    print("Verify: http://127.0.0.1:5001/verify-papers")

    print("=" * 55)

    app.run(
        host="127.0.0.1",
        port=5001,
        debug=True,
        use_reloader=False
    )
