import csv
import time
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer
)

from sign_all_papers import sign_all_papers
from verify_keys import verify_all_papers


BASE_DIR = Path(__file__).resolve().parent

CSV_DIR = BASE_DIR / "generated_papers"
OUTPUT_DIR = BASE_DIR / "generated_papers" / "pdf"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def generate_single_centre_pdf(csv_file, centre_id, styles):

    with open(csv_file, "r", newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        questions = list(reader)

    if not questions:
        raise ValueError(f"No questions found for Centre {centre_id}")

    title_style = ParagraphStyle(
        "PaperTitle",
        parent=styles["Title"],
        alignment=TA_CENTER,
        fontSize=16,
        spaceAfter=15
    )

    question_style = ParagraphStyle(
        "Question",
        parent=styles["Normal"],
        fontSize=10,
        leading=15,
        spaceAfter=6
    )

    option_style = ParagraphStyle(
        "Option",
        parent=styles["Normal"],
        fontSize=10,
        leftIndent=20,
        leading=14
    )

    # 1. Generate question paper

    question_path = OUTPUT_DIR / f"Centre_{centre_id}_Question_Paper.pdf"

    doc = SimpleDocTemplate(
        str(question_path),
        pagesize=A4,
        rightMargin=45,
        leftMargin=45,
        topMargin=45,
        bottomMargin=45
    )

    elements = [
        Paragraph("CYBERQUARLET - QUESTION PAPER", title_style),
        Paragraph(f"<b>Centre:</b> {centre_id}", styles["Normal"]),
        Paragraph(
            f"<b>Total Questions:</b> {len(questions)}",
            styles["Normal"]
        ),
        Spacer(1, 20)
    ]

    for index, q in enumerate(questions, start=1):

        # Supports both "question" and "question_text" column names
        question_text = escape(
            q.get("question") or q.get("question_text") or ""
        )

        elements.append(Paragraph(
            f"<b>Q{index}.</b> {question_text}",
            question_style
        ))

        for option in ["A", "B", "C", "D"]:
            option_text = escape(q.get(option, "") or "")

            elements.append(Paragraph(
                f"{option}. {option_text}",
                option_style
            ))

        elements.append(Spacer(1, 12))

    doc.build(elements)

    # 2. Generate answer key

    answer_path = OUTPUT_DIR / f"Centre_{centre_id}_Answer_Key.pdf"

    answer_doc = SimpleDocTemplate(
        str(answer_path),
        pagesize=A4,
        rightMargin=45,
        leftMargin=45,
        topMargin=45,
        bottomMargin=45
    )

    answer_elements = [
        Paragraph("CYBERQUARLET - ANSWER KEY", title_style),
        Paragraph(f"<b>Centre:</b> {centre_id}", styles["Normal"]),
        Spacer(1, 20)
    ]

    for index, q in enumerate(questions, start=1):

        answer = escape(q.get("answer", "") or "")
        question_id = escape(str(q.get("id", "") or ""))

        answer_elements.append(Paragraph(
            f"Question {index} - ID: {question_id} - "
            f"<b>Answer: {answer}</b>",
            question_style
        ))

    answer_doc.build(answer_elements)

    print(f"Centre {centre_id}: 2 PDFs generated.")

    return 2


def generate_pdfs():

    csv_files = sorted(
        CSV_DIR.glob("centre_*_paper.csv"),
        key=lambda path: int(path.stem.split("_")[1])
    )

    if len(csv_files) != 500:
        raise RuntimeError(
            f"Expected 500 CSV papers, found {len(csv_files)}. "
            "Click 'Generate all papers' first."
        )

    print(f"Found {len(csv_files)} CSV question papers.")

    # Remove old PDFs and signatures so counts always match
    def safe_delete(path):
        for _ in range(5):
            try:
                path.unlink()
                return
            except PermissionError:
                time.sleep(0.5)
        raise RuntimeError(
            f"{path.name} is locked by another program. "
            "Close any PDF viewer/browser tab showing it and pause OneDrive sync."
        )

    for old in OUTPUT_DIR.glob("*.pdf"):
        safe_delete(old)

    sig_dir = OUTPUT_DIR / "signatures"
    if sig_dir.exists():
        for old in sig_dir.glob("*"):
            if old.is_file():
                safe_delete(old)

    styles = getSampleStyleSheet()
    total_pdfs = 0

    # 1. Generate PDFs for all centres

    print("\n===== PDF GENERATION =====")

    for csv_file in csv_files:

        centre_id = csv_file.stem.split("_")[1]

        total_pdfs += generate_single_centre_pdf(
            csv_file,
            centre_id,
            styles
        )

    print(f"\nTotal PDFs generated: {total_pdfs}")

    # 2. Digitally sign all PDFs

    print("\n===== DIGITAL SIGNING =====")

    signed_count = sign_all_papers()

    if signed_count != total_pdfs:
        raise RuntimeError(
            f"Expected {total_pdfs} signatures, but got {signed_count}."
        )

    # 3. Verify all signatures

    print("\n===== SIGNATURE VERIFICATION =====")

    verification = verify_all_papers()

    if not isinstance(verification, dict) or not verification.get("success"):
        raise RuntimeError(f"Signature verification failed: {verification}")

    if verification.get("total") != total_pdfs:
        raise RuntimeError(
            "Verified PDF count does not match generated PDFs."
        )

    print("\n====================================")
    print(" CYBERQUARLET WORKFLOW COMPLETED")
    print("====================================")
    print("Centres processed: 500")
    print(f"PDFs generated: {total_pdfs}")
    print(f"PDFs signed: {signed_count}")
    print(f"PDFs verified: {verification.get('authentic')}")
    print(f"Tampered: {verification.get('tampered')}")
    print(f"Missing: {verification.get('missing')}")
    print("====================================")

    return True


if __name__ == "__main__":

    try:
        generate_pdfs()
    except Exception as error:
        print("ERROR:", error)
        raise SystemExit(1)