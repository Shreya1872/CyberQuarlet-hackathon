
import pandas as pd
import random
import hashlib
import json
from pathlib import Path
from collections import Counter

# -------------------------------
# CONFIGURATION
# -------------------------------

INPUT_FILE = Path("data.py/questions.csv")
OUTPUT_DIR = Path("generated_papers")

TOTAL_CENTRES = 500
QUESTIONS_PER_TOPIC = 9
MAX_PER_SETTER = 6
MASTER_SEED = 2026

# -------------------------------
# LOAD QUESTION BANK
# -------------------------------

df = pd.read_csv(INPUT_FILE)

required_columns = {
    "id", "topic", "setter", "difficulty",
    "question", "A", "B", "C", "D", "answer"
}

if not required_columns.issubset(df.columns):
    raise ValueError("Question CSV is missing required columns.")

if df["id"].duplicated().any():
    raise ValueError("Duplicate question IDs found.")

topics = sorted(df["topic"].dropna().unique())

if len(topics) != 10:
    raise ValueError(
        f"Expected 10 topics, but found {len(topics)}: {topics}"
    )

for topic in topics:
    available = df[df["topic"] == topic]
    if len(available) < QUESTIONS_PER_TOPIC:
        raise ValueError(f"Not enough questions for topic: {topic}")

OUTPUT_DIR.mkdir(exist_ok=True)
(OUTPUT_DIR / "online").mkdir(exist_ok=True)
(OUTPUT_DIR / "offline").mkdir(exist_ok=True)

# Reproducible offline-centre assignment
centre_ids = list(range(1, TOTAL_CENTRES + 1))
assignment_rng = random.Random(MASTER_SEED)
offline_centres = set(
    assignment_rng.sample(centre_ids, TOTAL_CENTRES // 5)
)

# -------------------------------
# GENERATE ONE PAPER
# -------------------------------

def generate_one_paper(centre_id):
    rng = random.Random(MASTER_SEED + centre_id)

    for attempt in range(1000):
        selected = []
        setter_counts = Counter()

        for topic in topics:
            candidates = (
                df[df["topic"] == topic]
                .sample(frac=1, random_state=rng.randint(0, 2**32 - 1))
                .to_dict("records")
            )

            chosen_for_topic = []

            # Prefer setters used fewer times in this paper.
            while len(chosen_for_topic) < QUESTIONS_PER_TOPIC:
                eligible = [
                    q for q in candidates
                    if q["id"] not in {
                        item["id"] for item in chosen_for_topic
                    }
                    and setter_counts[q["setter"]] < MAX_PER_SETTER
                ]

                if not eligible:
                    break

                lowest_count = min(
                    setter_counts[q["setter"]] for q in eligible
                )

                preferred = [
                    q for q in eligible
                    if setter_counts[q["setter"]] == lowest_count
                ]

                question = rng.choice(preferred)
                chosen_for_topic.append(question)
                setter_counts[question["setter"]] += 1

            if len(chosen_for_topic) != QUESTIONS_PER_TOPIC:
                break

            selected.extend(chosen_for_topic)

        if len(selected) == 90:
            paper = pd.DataFrame(selected)
            paper = paper.sample(
                frac=1,
                random_state=rng.randint(0, 2**32 - 1)
            ).reset_index(drop=True)

            return paper

    raise RuntimeError(
        f"Could not generate a valid paper for Centre {centre_id}. "
        "Check topic/setter distribution in the question bank."
    )


# -------------------------------
# GENERATE 500 CENTRE PAPERS
# -------------------------------

summary = []

for centre_id in centre_ids:
    paper = generate_one_paper(centre_id)

    # Validate paper rules
    assert len(paper) == 90
    assert paper["id"].nunique() == 90
    assert all(
        paper["topic"].value_counts().get(topic, 0) == 9
        for topic in topics
    )
    assert paper["setter"].value_counts().max() <= MAX_PER_SETTER

    mode = (
        "offline" if centre_id in offline_centres
        else "online"
    )

    folder = OUTPUT_DIR / mode
    paper_path = folder / f"centre_{centre_id}.csv"

    paper.to_csv(paper_path, index=False)

    # SHA-256 fingerprint of the exact CSV file
    paper_bytes = paper_path.read_bytes()
    paper_hash = hashlib.sha256(paper_bytes).hexdigest()

    # Compact offline verification manifest
    manifest = {
        "c": centre_id,
        "m": mode,
        "h": paper_hash,
        "n": 90
    }

    manifest_path = folder / f"centre_{centre_id}_manifest.json"

    manifest_bytes = json.dumps(
        manifest, separators=(",", ":")
    ).encode("utf-8")

    if mode == "offline" and len(manifest_bytes) > 200:
        raise RuntimeError(
            f"Offline manifest exceeds 200 bytes for Centre {centre_id}"
        )

    manifest_path.write_bytes(manifest_bytes)

    summary.append({
        "centre_id": centre_id,
        "mode": mode,
        "question_count": len(paper),
        "sha256": paper_hash
    })

    print(
        f"Centre {centre_id}: {mode.upper()} paper generated "
        f"({len(paper)} questions)"
    )

# -------------------------------
# SAVE MASTER SUMMARY
# -------------------------------

summary_df = pd.DataFrame(summary)
summary_df.to_csv(
    OUTPUT_DIR / "all_centres_summary.csv",
    index=False
)

print("\n========== GENERATION COMPLETE ==========")
print("Total centres:", len(summary_df))
print("Online centres:", (summary_df["mode"] == "online").sum())
print("Offline centres:", (summary_df["mode"] == "offline").sum())
print("Total question placements:", summary_df["question_count"].sum())
print("Output folder:", OUTPUT_DIR.resolve())
