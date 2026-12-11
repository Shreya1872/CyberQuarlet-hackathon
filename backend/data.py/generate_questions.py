
import pandas as pd
import random
import os
import argparse

# Get the backend folder location
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Dataset location
DATASET_PATH = os.path.join(BASE_DIR, "questions.csv")

# Output folders
PAPER_FOLDER = os.path.join(BASE_DIR, "generated_papers")
KEY_FOLDER = os.path.join(BASE_DIR, "keys")


def load_dataset():

    if not os.path.exists(DATASET_PATH):
        raise FileNotFoundError(
            f"Dataset not found: {DATASET_PATH}"
        )

    df = pd.read_csv(DATASET_PATH)

    required_columns = [
        "id", "topic", "setter", "difficulty",
        "question", "A", "B", "C", "D", "answer"
    ]

    for col in required_columns:
        if col not in df.columns:
            raise ValueError(f"Missing column: {col}")

    df = df.dropna(subset=required_columns)

    df["difficulty"] = (
        df["difficulty"].astype(str).str.strip().str.lower()
    )

    df["topic"] = df["topic"].astype(str).str.strip()

    df["answer"] = (
        df["answer"].astype(str).str.strip().str.upper()
    )

    if not df["answer"].isin(["A", "B", "C", "D"]).all():
        raise ValueError("Invalid answer found in dataset.")

    return df


def generate_paper(df, centre_id, total_questions=30):

    if total_questions > len(df):
        raise ValueError("Not enough questions in dataset.")

    # Create a separate random selection for each centre
    rng = random.Random(centre_id)

    # Group questions by topic and difficulty
    groups = [
        group for _, group in
        df.groupby(["topic", "difficulty"])
    ]

    rng.shuffle(groups)

    selected = []
    remaining = total_questions

    # Distribute questions across topic/difficulty groups
    while remaining > 0:
        progress = False

        for group in groups:
            if remaining == 0:
                break

            available = group[
                ~group["id"].isin(
                    [q["id"] for q in selected]
                )
            ]

            if len(available) > 0:
                question = available.sample(
                    n=1,
                    random_state=rng.randint(0, 999999)
                ).iloc[0]

                selected.append(question.to_dict())
                remaining -= 1
                progress = True

        if not progress:
            raise ValueError("Unable to select enough questions.")

    paper = pd.DataFrame(selected)

    # Shuffle question order
    paper = paper.sample(
        frac=1,
        random_state=centre_id
    ).reset_index(drop=True)

    paper.insert(
        0, "question_number",
        range(1, len(paper) + 1)
    )

    # Create output folders
    os.makedirs(PAPER_FOLDER, exist_ok=True)
    os.makedirs(KEY_FOLDER, exist_ok=True)

    # Save question paper without correct answers
    paper_columns = [
        "question_number", "id", "topic",
        "difficulty", "question", "A", "B", "C", "D"
    ]

    paper_path = os.path.join(
        PAPER_FOLDER,
        f"centre_{centre_id}_paper.csv"
    )

    paper[paper_columns].to_csv(
        paper_path, index=False
    )

    # Save separate answer key
    key_columns = ["question_number", "id", "answer"]

    key_path = os.path.join(
        KEY_FOLDER,
        f"centre_{centre_id}_key.csv"
    )

    paper[key_columns].to_csv(
        key_path, index=False
    )

    print(f"\nCentre {centre_id} paper generated!")
    print(f"Questions: {len(paper)}")
    print(f"Paper saved: {paper_path}")
    print(f"Answer key saved: {key_path}")

    return paper


def generate_multiple_centres(
    start_centre, end_centre, total_questions
):

    df = load_dataset()

    for centre in range(start_centre, end_centre + 1):

        generate_paper(
            df,
            centre,
            total_questions
        )

    print("\nAll question papers generated successfully!")


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--start", type=int, default=101
    )

    parser.add_argument(
        "--end", type=int, default=120
    )

    parser.add_argument(
        "--count", type=int, default=30
    )

    args = parser.parse_args()

    generate_multiple_centres(
        args.start,
        args.end,
        args.count
    )
