
import sqlite3

DB_NAME = "ghost_paper.db"


def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def create_tables():
    conn = get_connection()
    cursor = conn.cursor()

    # 1. Setters table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS setters (
        setter_id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL
    )
    """)

    # 2. Questions table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS questions (
        question_id INTEGER PRIMARY KEY AUTOINCREMENT,
        csv_id TEXT UNIQUE,
        question_text TEXT NOT NULL,
        topic TEXT NOT NULL,
        difficulty TEXT NOT NULL,
        option_a TEXT,
        option_b TEXT,
        option_c TEXT,
        option_d TEXT,
        correct_answer TEXT,
        setter_id INTEGER NOT NULL,
        FOREIGN KEY (setter_id) REFERENCES setters(setter_id)
    )
    """)

    # 3. Exams table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS exams (
        exam_id INTEGER PRIMARY KEY AUTOINCREMENT,
        exam_name TEXT NOT NULL,
        exam_date TEXT NOT NULL,
        status TEXT DEFAULT 'DRAFT'
    )
    """)

    # 4. Exam questions table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS exam_questions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        exam_id INTEGER NOT NULL,
        question_id INTEGER NOT NULL,
        FOREIGN KEY (exam_id) REFERENCES exams(exam_id),
        FOREIGN KEY (question_id) REFERENCES questions(question_id),
        UNIQUE(exam_id, question_id)
    )
    """)

    # 5. Approvals table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS approvals (
        approval_id INTEGER PRIMARY KEY AUTOINCREMENT,
        exam_id INTEGER NOT NULL,
        trustee_id TEXT NOT NULL,
        approved INTEGER NOT NULL,
        approved_at TEXT,
        FOREIGN KEY (exam_id) REFERENCES exams(exam_id),
        UNIQUE(exam_id, trustee_id)
    )
    """)
    # 6. Trustee approvals table (for dashboard)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS trustee_approvals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    trustee_id TEXT NOT NULL UNIQUE,
    approved_at TEXT NOT NULL
    )
    """)

    # 6. Audit logs table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS audit_logs (
        log_id INTEGER PRIMARY KEY AUTOINCREMENT,
        actor TEXT NOT NULL,
        action TEXT NOT NULL,
        timestamp TEXT NOT NULL,
        details TEXT
    )
    """)

    # Database migration for existing databases
    cursor.execute("PRAGMA table_info(questions)")
    existing_columns = [
        row["name"] for row in cursor.fetchall()
    ]

    new_columns = {
        "csv_id": "TEXT",
        "option_a": "TEXT",
        "option_b": "TEXT",
        "option_c": "TEXT",
        "option_d": "TEXT",
        "correct_answer": "TEXT"
    }

    for column, data_type in new_columns.items():
        if column not in existing_columns:
            cursor.execute(
                f"ALTER TABLE questions ADD COLUMN {column} {data_type}"
            )

    # Ensure CSV IDs are unique
    cursor.execute("""
    CREATE UNIQUE INDEX IF NOT EXISTS idx_questions_csv_id
    ON questions(csv_id)
    """)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    create_tables()
    print("GHOST PAPER database created successfully!")
    print("All 6 database tables are ready!")
