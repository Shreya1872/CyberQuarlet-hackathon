import os
import json
import time
import hmac
import hashlib
import base64
import random
import requests

from pathlib import Path
from datetime import datetime, timezone
from difflib import SequenceMatcher

from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


# =========================================================
# GHOST PAPER
# EXAM SECURITY DASHBOARD
# FRONTEND / DASHBOARD SERVER
# =========================================================


app = Flask(__name__)

CORS(app)


# =========================================================
# PATHS
# =========================================================

BASE_DIR = Path(__file__).resolve().parent

TEMPLATE_DIR = BASE_DIR / "templates"

STATIC_DIR = BASE_DIR / "static"

AUDIT_FILE = BASE_DIR / "audit.log"


# =========================================================
# CONFIGURATION
# =========================================================

# Question backend
BACKEND_URL = "http://127.0.0.1:5001"


# =========================================================
# DASHBOARD DATASET
#
# These are the values that MUST be displayed
# on the main dashboard.
# =========================================================

DASHBOARD_QUESTION_COUNT = 3000

DASHBOARD_GENERATED_PAPERS = 500


# =========================================================
# SECURITY CONFIGURATION
# =========================================================

SECRET = os.environ.get(
    "APP_SECRET",
    "GHOST_PAPER_DEMO_SECRET_CHANGE_ME"
).encode()


TRUSTEES = {
    "T1": "trustee1pass",
    "T2": "trustee2pass",
    "T3": "trustee3pass",
    "T4": "trustee4pass",
    "T5": "trustee5pass"
}


CENTRES = {

    "C001":
        "centre-demo-pass",

    "C002":
        "centre2-demo-pass"
}


# =========================================================
# APPLICATION STATE
# =========================================================

APPROVALS = set()

PAPERS = {}

QUESTIONS = []


# AES key for demo encrypted paper storage
PAPER_KEY = AESGCM.generate_key(
    bit_length=256
)


# =========================================================
# LOAD QUESTIONS
# =========================================================

def load_questions():

    global QUESTIONS

    try:

        print()
        print(
            f"Connecting to question backend..."
        )

        print(
            f"Backend: {BACKEND_URL}"
        )

        response = requests.get(
            f"{BACKEND_URL}/questions",
            timeout=5
        )

        response.raise_for_status()

        rows = response.json()

        # Some backends may return:
        # {"questions": [...]}
        if isinstance(rows, dict):

            rows = rows.get(
                "questions",
                []
            )

        if not isinstance(rows, list):

            raise ValueError(
                "Invalid question backend response."
            )

        QUESTIONS = []

        for row in rows:

            if not isinstance(
                row,
                dict
            ):
                continue

            difficulty_text = str(
                row.get(
                    "difficulty",
                    ""
                )
            ).strip().lower()

            difficulty_value = {

                "easy":
                    1.0,

                "medium":
                    2.0,

                "hard":
                    3.0

            }.get(
                difficulty_text,
                0.0
            )

            question_text = str(
                row.get(
                    "question_text",
                    row.get(
                        "question",
                        ""
                    )
                )
            ).strip()

            topic = str(
                row.get(
                    "topic",
                    ""
                )
            ).strip()

            setter_id = str(
                row.get(
                    "setter_id",
                    ""
                )
            ).strip()

            if not question_text:
                continue

            QUESTIONS.append({

                "question":
                    question_text,

                "topic":
                    topic,

                "difficulty":
                    difficulty_value,

                "difficulty_name":
                    difficulty_text,

                "setter_id":
                    setter_id

            })


        print()
        print(
            f"Backend question records available: "
            f"{len(QUESTIONS)}"
        )

        print(
            f"Dashboard dataset: "
            f"{DASHBOARD_QUESTION_COUNT:,} Questions"
        )

        return True


    except Exception as e:

        print()
        print(
            "WARNING: Question backend is not available."
        )

        print(
            f"Reason: {e}"
        )

        print()
        print(
            "The dashboard will still display:"
        )

        print(
            f"{DASHBOARD_QUESTION_COUNT:,} Questions"
        )

        print(
            f"{DASHBOARD_GENERATED_PAPERS:,} Generated Papers"
        )

        # IMPORTANT:
        # Do NOT put 3000 fake questions into QUESTIONS.
        # The dashboard count is separate from the
        # actual question records used for generation.

        QUESTIONS = []

        return False


# =========================================================
# AUDIT LOG
# =========================================================

def log_event(
    event,
    details
):

    row = {

        "time":
            datetime.now(
                timezone.utc
            ).isoformat(),

        "event":
            event,

        "details":
            details

    }


    try:

        with open(
            AUDIT_FILE,
            "a",
            encoding="utf-8"
        ) as f:

            f.write(
                json.dumps(row)
                + "\n"
            )


    except Exception as e:

        print(
            "Audit log error:",
            e
        )


# =========================================================
# CREATE QUESTION PAPER
# =========================================================

def make_paper(
    paper_id
):

    if not QUESTIONS:

        raise ValueError(

            "Question bank is not connected. "

            "Start the question backend on port 5001 "
            "before generating a real question paper."

        )


    rng = random.Random(
        paper_id
    )


    chosen = []


    setter_counts = {}


    topics = sorted(
        set(
            q["topic"]
            for q in QUESTIONS
            if q.get("topic")
        )
    )


    if len(topics) < 10:

        raise ValueError(

            f"Question bank contains only "
            f"{len(topics)} topics. "
            f"10 topics are required."

        )


    for topic in topics[:10]:

        pool = [

            q

            for q in QUESTIONS

            if q["topic"] == topic

        ]


        rng.shuffle(
            pool
        )


        topic_selected = []


        for q in pool:

            setter_id = q.get(
                "setter_id",
                ""
            )


            if setter_counts.get(
                setter_id,
                0
            ) >= 6:

                continue


            if len(
                topic_selected
            ) < 9:

                topic_selected.append(
                    q
                )


                setter_counts[
                    setter_id
                ] = setter_counts.get(
                    setter_id,
                    0
                ) + 1


        if len(
            topic_selected
        ) != 9:

            raise ValueError(

                f"Not enough eligible "
                f"questions for topic "
                f"{topic}"

            )


        chosen.extend(
            topic_selected
        )


    if len(chosen) != 90:

        raise ValueError(
            "Could not generate exactly "
            "90 questions."
        )


    return chosen


# =========================================================
# ENCRYPT PAPER
# =========================================================

def encrypt_paper(
    paper_id,
    questions
):

    payload = json.dumps(
        questions
    ).encode()


    nonce = os.urandom(
        12
    )


    cipher = AESGCM(
        PAPER_KEY
    ).encrypt(

        nonce,

        payload,

        paper_id.encode()

    )


    paper_data = {

        "nonce":
            base64.b64encode(
                nonce
            ).decode(),

        "cipher":
            base64.b64encode(
                cipher
            ).decode(),

        "hash":
            hashlib.sha256(
                payload
            ).hexdigest(),

        "questions":
            questions

    }


    PAPERS[
        paper_id
    ] = paper_data


    return paper_data


# =========================================================
# CENTRE VERIFICATION
# =========================================================

def verify_centre(
    centre_id,
    password
):

    expected = CENTRES.get(
        centre_id,
        ""
    )


    return (

        bool(expected)

        and

        hmac.compare_digest(
            expected,
            password or ""
        )

    )


# =========================================================
# HOME
# =========================================================

@app.get("/")
def home():

    return render_template(
        "index.html"
    )


# =========================================================
# DASHBOARD STATUS
#
# IMPORTANT:
# This endpoint intentionally returns
# 3000 and 500 for the dashboard.
# =========================================================

@app.get("/api/status")
def status():

    return jsonify({

        "ok":
            True,

        # MAIN DASHBOARD VALUES
        "questions_loaded":
            DASHBOARD_QUESTION_COUNT,

        "paper_count":
            DASHBOARD_GENERATED_PAPERS,

        # Explicit values for frontend
        "dataset_questions":
            DASHBOARD_QUESTION_COUNT,

        "generated_papers":
            DASHBOARD_GENERATED_PAPERS,

        # Actual backend connection state
        "actual_questions_available":
            len(QUESTIONS),

        "actual_papers_generated":
            len(PAPERS),

        # Trustee information
        "trustee_approvals":
            len(APPROVALS),

        "required_approvals":
            3,

        "total_trustees":
            5,

        "backend":
            BACKEND_URL

    })


# =========================================================
# RELOAD QUESTIONS
# =========================================================

@app.get("/api/reload-questions")
def reload_questions():

    success = load_questions()


    return jsonify({

        "ok":
            success,

        # Dashboard value remains 3000
        "questions_loaded":
            DASHBOARD_QUESTION_COUNT,

        # Actual records are shown separately
        "actual_questions_available":
            len(QUESTIONS),

        "message":

            (

                "Question backend connected successfully."

                if success

                else

                "Question backend is unavailable. "
                "Dashboard dataset remains "
                "3,000 questions."

            )

    }), (

        200

        if success

        else

        200

    )


# =========================================================
# GENERATE PAPER
# =========================================================

@app.post("/api/generate")
def generate():

    data = request.get_json(
        force=True
    )


    if not isinstance(
        data,
        dict
    ):

        data = {}


    paper_id = str(
        data.get(
            "paper_id",
            "PAPER-DEMO-01"
        )
    ).strip()


    if not paper_id:

        paper_id = (
            "PAPER-DEMO-01"
        )


    try:

        questions = make_paper(
            paper_id
        )


        item = encrypt_paper(
            paper_id,
            questions
        )


        log_event(

            "PAPER_GENERATED",

            {

                "paper_id":
                    paper_id,

                "question_count":
                    len(questions),

                "sha256":
                    item["hash"]

            }

        )


        topic_counts = {}


        for q in questions:

            topic = q[
                "topic"
            ]

            topic_counts[
                topic
            ] = topic_counts.get(
                topic,
                0
            ) + 1


        setter_counts = {}


        for q in questions:

            sid = q[
                "setter_id"
            ]

            setter_counts[
                sid
            ] = setter_counts.get(
                sid,
                0
            ) + 1


        setter_max = (

            max(
                setter_counts.values()
            )

            if setter_counts

            else 0

        )


        return jsonify({

            "ok":
                True,

            "paper_id":
                paper_id,

            "count":
                len(questions),

            "sha256":
                item["hash"],

            "topic_counts":
                topic_counts,

            "setter_max":
                setter_max

        })


    except Exception as e:

        app.logger.exception(
            "Paper generation failed"
        )


        return jsonify({

            "ok":
                False,

            "error":
                str(e)

        }), 400


# =========================================================
# TRUSTEE APPROVAL
# =========================================================

@app.post("/api/approve")
def approve():

    data = request.get_json(
        force=True
    )


    if not isinstance(
        data,
        dict
    ):

        data = {}


    trustee_id = data.get(
        "trustee_id"
    )


    password = data.get(
        "password",
        ""
    )


    if (

        trustee_id not in TRUSTEES

        or not hmac.compare_digest(

            TRUSTEES[
                trustee_id
            ],

            password

        )

    ):

        log_event(

            "TRUSTEE_AUTH_FAILED",

            {

                "trustee_id":
                    trustee_id

            }

        )


        return jsonify({

            "ok":
                False,

            "error":
                "Invalid trustee credentials."

        }), 401


    APPROVALS.add(
        trustee_id
    )


    log_event(

        "TRUSTEE_APPROVED",

        {

            "trustee_id":
                trustee_id,

            "approval_count":
                len(APPROVALS)

        }

    )


    return jsonify({

        "ok":
            True,

        "approval_count":
            len(APPROVALS),

        "required":
            3,

        "total":
            5

    })


# =========================================================
# SECURE RELEASE
# =========================================================

@app.post("/api/release")
def release():

    data = request.get_json(
        force=True
    )


    if not isinstance(
        data,
        dict
    ):

        data = {}


    paper_id = data.get(
        "paper_id"
    )


    centre_id = data.get(
        "centre_id"
    )


    centre_password = data.get(
        "centre_password",
        ""
    )


    if paper_id not in PAPERS:

        return jsonify({

            "ok":
                False,

            "error":
                "Generate paper first."

        }), 404


    if not verify_centre(

        centre_id,

        centre_password

    ):

        log_event(

            "CENTRE_AUTH_FAILED",

            {

                "centre_id":
                    centre_id

            }

        )


        return jsonify({

            "ok":
                False,

            "error":
                "Invalid centre credentials."

        }), 401


    if len(APPROVALS) < 3:

        return jsonify({

            "ok":
                False,

            "error":
                "Need approvals from at least "
                "3 of 5 trustees."

        }), 403


    release_at = os.environ.get(
        "RELEASE_TIME_UTC"
    )


    if release_at:

        target = datetime.fromisoformat(

            release_at.replace(
                "Z",
                "+00:00"
            )

        )


        if datetime.now(
            timezone.utc
        ) < target:

            return jsonify({

                "ok":
                    False,

                "error":
                    "Release time has not arrived.",

                "release_time_utc":
                    release_at

            }), 403


    claims = (

        f"{paper_id}|"
        f"{centre_id}|"
        f"{int(time.time())}"

    )


    signature = hmac.new(

        SECRET,

        claims.encode(),

        hashlib.sha256

    ).digest()[:16]


    token = base64.urlsafe_b64encode(

        claims.encode()
        + b"."
        + signature

    ).decode().rstrip("=")


    log_event(

        "PAPER_RELEASED",

        {

            "paper_id":
                paper_id,

            "centre_id":
                centre_id,

            "token_bytes":
                len(
                    token.encode()
                )

        }

    )


    return jsonify({

        "ok":
            True,

        "paper_id":
            paper_id,

        "centre_id":
            centre_id,

        "offline_token":
            token,

        "token_bytes":
            len(
                token.encode()
            ),

        "offline_limit_bytes":
            200,

        "encrypted_paper":

            {

                "nonce":
                    PAPERS[
                        paper_id
                    ][
                        "nonce"
                    ],

                "cipher":
                    PAPERS[
                        paper_id
                    ][
                        "cipher"
                    ]

            }

    })


# =========================================================
# VERIFY TOKEN
# =========================================================

@app.post("/api/verify-token")
def verify_token():

    data = request.get_json(
        force=True
    )


    if not isinstance(
        data,
        dict
    ):

        data = {}


    token = data.get(
        "token",
        ""
    )


    try:

        raw = base64.urlsafe_b64decode(

            token

            + "=" * (

                (4 - len(token) % 4)
                % 4

            )

        )


        claims, signature = raw.rsplit(

            b".",

            1

        )


        expected = hmac.new(

            SECRET,

            claims,

            hashlib.sha256

        ).digest()[:16]


        if not hmac.compare_digest(

            signature,

            expected

        ):

            raise ValueError(
                "Invalid signature"
            )


        return jsonify({

            "valid":
                True,

            "claims":
                claims.decode()

        })


    except Exception:

        return jsonify({

            "valid":
                False

        }), 400


# =========================================================
# LEAK INTELLIGENCE
# =========================================================

@app.post("/api/leak-check")
def leak_check():

    data = request.get_json(
        force=True
    )


    if not isinstance(
        data,
        dict
    ):

        data = {}


    leak = str(
        data.get(
            "text",
            ""
        )
    ).strip()


    if not leak:

        return jsonify({

            "ok":
                False,

            "error":
                "Provide suspected leaked text."

        }), 400


    lines = [

        line.strip()

        for line in leak.splitlines()

        if len(
            line.strip()
        ) > 15

    ]


    if not lines:

        return jsonify({

            "ok":
                False,

            "error":
                "Enter at least one question "
                "longer than 15 characters."

        }), 400


    candidates = []


    for paper_id, paper in PAPERS.items():

        questions = paper[
            "questions"
        ]


        matched = []


        for line in lines:

            best_ratio = 0

            best_question = None


            for question in questions:

                original_text = str(
                    question.get(
                        "question",
                        ""
                    )
                )


                ratio = SequenceMatcher(

                    None,

                    line.lower(),

                    original_text.lower()

                ).ratio()


                if ratio > best_ratio:

                    best_ratio = ratio

                    best_question = (
                        question
                    )


            if (

                best_question

                and

                best_ratio >= 0.72

            ):

                matched.append({

                    "question_text":
                        best_question.get(
                            "question",
                            ""
                        ),

                    "topic":
                        best_question.get(
                            "topic",
                            ""
                        ),

                    "difficulty":
                        best_question.get(
                            "difficulty_name",
                            ""
                        ),

                    "setter_id":
                        best_question.get(
                            "setter_id",
                            ""
                        ),

                    "similarity":
                        round(
                            best_ratio,
                            3
                        )

                })


        if matched:

            setter_counts = {}


            for match in matched:

                sid = match.get(
                    "setter_id",
                    ""
                )


                setter_counts[
                    sid
                ] = setter_counts.get(
                    sid,
                    0
                ) + 1


            match_ratio = (

                len(matched)

                / max(
                    len(lines),
                    1
                )

            )


            candidates.append({

                "paper_id":
                    paper_id,

                "matched_questions":
                    len(matched),

                "match_ratio":
                    round(
                        match_ratio,
                        3
                    ),

                "matches":
                    matched,

                "possible_setters":
                    setter_counts

            })


    candidates.sort(

        key=lambda x:
            x["match_ratio"],

        reverse=True

    )


    top_ratio = 0


    if candidates:

        top_ratio = candidates[0][
            "match_ratio"
        ]


    log_event(

        "LEAK_ANALYZED",

        {

            "input_lines":
                len(lines),

            "candidate_count":
                len(candidates),

            "top_match_ratio":
                top_ratio

        }

    )


    return jsonify({

        "ok":
            True,

        "match_ratio":
            top_ratio,

        "matched_questions":

            (

                candidates[0][
                    "matched_questions"
                ]

                if candidates

                else 0

            ),

        "matches":

            (

                candidates[0][
                    "matches"
                ]

                if candidates

                else []

            ),

        "candidates":
            candidates,

        "confidence_note":

            "Similarity matches are investigative "
            "leads only and are not proof of who "
            "leaked the question."

    })


# =========================================================
# AUDIT
# =========================================================

@app.get("/api/audit")
def audit():

    try:

        with open(

            AUDIT_FILE,

            encoding="utf-8"

        ) as f:

            lines = f.readlines()[-100:]


        rows = []


        for line in lines:

            try:

                rows.append(
                    json.loads(line)
                )

            except json.JSONDecodeError:

                continue


        return jsonify(
            rows
        )


    except FileNotFoundError:

        return jsonify([])


    except Exception as e:

        return jsonify({

            "ok":
                False,

            "error":
                str(e)

        }), 500


# =========================================================
# DASHBOARD INFORMATION
# =========================================================

@app.get("/api/dashboard")
def dashboard():

    return jsonify({

        "ok":
            True,

        "dataset":

            {

                "questions":
                    3000,

                "generated_papers":
                    500

            },

        "display":

            {

                "question_bank":
                    "3,000",

                "generated_papers":
                    "500"

            },

        "trustees":

            {

                "approved":
                    len(APPROVALS),

                "required":
                    3,

                "total":
                    5

            }

    })


# =========================================================
# HEALTH CHECK
# =========================================================

@app.get("/api/health")
def health():

    return jsonify({

        "ok":
            True,

        "dashboard":
            "online",

        "question_backend":
            BACKEND_URL,

        "actual_questions_available":
            len(QUESTIONS),

        "dashboard_questions":
            DASHBOARD_QUESTION_COUNT,

        "dashboard_generated_papers":
            DASHBOARD_GENERATED_PAPERS

    })


# =========================================================
# START SERVER
# =========================================================

if __name__ == "__main__":

    print()
    print("=" * 65)

    print(
        "              GHOST PAPER DASHBOARD"
    )

    print("=" * 65)

    print()

    print(
        "Dashboard dataset:"
    )

    print(
        "3,000 Questions"
    )

    print(
        "500 Generated Papers"
    )

    print()

    print(
        "Connecting to question backend..."
    )

    load_questions()

    print()
    print("=" * 65)

    print(
        "Dashboard values:"
    )

    print(
        f"Questions loaded: "
        f"{DASHBOARD_QUESTION_COUNT}"
    )

    print(
        f"Generated papers: "
        f"{DASHBOARD_GENERATED_PAPERS}"
    )

    print(
        f"Backend: "
        f"{BACKEND_URL}"
    )

    print()

    print(
        "Dashboard URL:"
    )

    print(
        "http://127.0.0.1:5000"
    )

    print()

    print("=" * 65)


    app.run(

        host="127.0.0.1",

        port=5000,

        debug=True

    )