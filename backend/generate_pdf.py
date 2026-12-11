
import csv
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

        question_text = escape(q.get("question", ""))

        elements.append(Paragraph(
            f"<b>Q{index}.</b> {question_text}",
            question_style
        ))

        for option in ["A", "B", "C", "D"]:
            option_text = escape(q.get(option, ""))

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

        answer = escape(q.get("answer", ""))
        question_id = escape(q.get("id", ""))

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
        print(f"ERROR: Expected 500 CSV files, found {len(csv_files)}")
        return False

    print(f"Found {len(csv_files)} CSV question papers.")

    styles = getSampleStyleSheet()

    total_pdfs = 0

    # 1. Generate PDFs for all centres

    print("\n===== PDF GENERATION =====")

    try:
        for csv_file in csv_files:

            centre_id = csv_file.stem.split("_")[1]

            total_pdfs += generate_single_centre_pdf(
                csv_file,
                centre_id,
                styles
            )

    except Exception as e:
        print("PDF generation error:", e)
        return False

    print(f"\nTotal PDFs generated: {total_pdfs}")

    # 2. Digitally sign all PDFs

    print("\n===== DIGITAL SIGNING =====")

    try:
        signed_count = sign_all_papers()

        if signed_count != total_pdfs:
            print(
                f"ERROR: Expected {total_pdfs} signatures, "
                f"but got {signed_count}."
            )
            return False

    except Exception as e:
        print("Signing error:", e)
        return False

    # 3. Verify all signatures

    print("\n===== SIGNATURE VERIFICATION =====")

    try:
        verification = verify_all_papers()

        if not verification["success"]:
            print("ERROR: Signature verification failed!")
            return False

        if verification["total"] != total_pdfs:
            print("ERROR: PDF verification count does not match.")
            return False

    except Exception as e:
        print("Verification error:", e)
        return False

    print("\n====================================")
    print(" CYBERQUARLET WORKFLOW COMPLETED")
    print("====================================")
    print("Centres processed: 500")
    print(f"PDFs generated: {total_pdfs}")
    print(f"PDFs signed: {signed_count}")
    print(f"PDFs verified: {verification['authentic']}")
    print(f"Tampered: {verification['tampered']}")
    print(f"Missing: {verification['missing']}")
    print("====================================")

    return True


if __name__ == "__main__":

    success = generate_pdfs()

    if not success:
        raise SystemExit(1)
