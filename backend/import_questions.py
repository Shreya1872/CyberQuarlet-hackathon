
import csv
from pathlib import Path
from database import get_connection, create_tables

BASE_DIR = Path(__file__).resolve().parent
CSV_FILE = BASE_DIR / "data.py" / "questions.csv"

def import_questions():

    create_tables()

    conn = get_connection()
    cursor = conn.cursor()

    try:
        # Create 40 setters
        for i in range(1, 41):
            name = f"S{i:02d}"
            email = f"s{i:02d}@ghostpaper.local"

            cursor.execute("""
                INSERT OR IGNORE INTO setters (name, email)
                VALUES (?, ?)
            """, (name, email))

        conn.commit()

        # Get setter IDs
        cursor.execute("SELECT setter_id, name FROM setters")

        setter_map = {
            row["name"]: row["setter_id"]
            for row in cursor.fetchall()
        }

        imported = 0
        skipped = 0

        # Read CSV file
        with open(CSV_FILE, "r", encoding="utf-8-sig", newline="") as file:

            reader = csv.DictReader(file)

            required = {
                "id", "topic", "setter", "difficulty",
                "question", "A", "B", "C", "D", "answer"
            }

            if not required.issubset(reader.fieldnames or []):
                raise ValueError("CSV columns are missing or incorrect")

            for row in reader:

                setter_id = setter_map[row["setter"]]

                cursor.execute("""
                    INSERT OR IGNORE INTO questions
                    (
                        csv_id, question_text, topic, difficulty,
                        option_a, option_b, option_c, option_d,
                        correct_answer, setter_id
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    row["id"],
                    row["question"],
                    row["topic"],
                    row["difficulty"],
                    row["A"],
                    row["B"],
                    row["C"],
                    row["D"],
                    row["answer"],
                    setter_id
                ))

                if cursor.rowcount == 1:
                    imported += 1
                else:
                    skipped += 1

        conn.commit()

        cursor.execute("SELECT COUNT(*) FROM questions")
        total_questions = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM setters")
        total_setters = cursor.fetchone()[0]

        print("\n===== GHOST PAPER IMPORT REPORT =====")
        print("New questions imported:", imported)
        print("Duplicate questions skipped:", skipped)
        print("Total questions in database:", total_questions)
        print("Total setters:", total_setters)
        print("=====================================")

    except Exception as error:
        conn.rollback()
        print("Import failed:", error)

    finally:
        conn.close()


if __name__ == "__main__":
    import_questions()

