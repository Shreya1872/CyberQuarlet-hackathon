
import pandas as pd
import random
from pathlib import Path
from collections import defaultdict, deque

# ==========================================
# CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

DATASET = BASE_DIR / "data.py" / "questions.csv"
OUTPUT_DIR = BASE_DIR / "generated_papers"

QUESTIONS_PER_TOPIC = 9
MAX_PER_SETTER = 6

START_CENTRE = 101
END_CENTRE = 600

MASTER_SEED = 2026


# ==========================================
# LOAD DATASET
# ==========================================

def load_questions():

    if not DATASET.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATASET}"
        )

    df = pd.read_csv(DATASET)

    required = [
        "id", "topic", "setter", "difficulty",
        "question", "A", "B", "C", "D", "answer"
    ]

    missing = [c for c in required if c not in df.columns]

    if missing:
        raise ValueError(f"Missing columns: {missing}")

    df = df.dropna(subset=required).copy()

    df["topic"] = df["topic"].astype(str).str.strip()
    df["setter"] = df["setter"].astype(str).str.strip()
    df["id"] = df["id"].astype(str).str.strip()

    if df["id"].duplicated().any():
        raise ValueError("Duplicate question IDs found.")

    if df["setter"].eq("").any():
        raise ValueError("Empty setter IDs found.")

    if df["topic"].nunique() != 10:
        raise ValueError(
            f"Expected 10 topics, found {df['topic'].nunique()}"
        )

    print("Dataset loaded:", len(df))
    print("Topics:", df["topic"].nunique())
    print("Setters:", df["setter"].nunique())

    return df


# ==========================================
# MAXIMUM FLOW ALGORITHM
# ==========================================

def calculate_allocation(df):

    topics = sorted(df["topic"].unique())
    setters = sorted(df["setter"].unique())

    source = 0
    topic_start = 1
    setter_start = topic_start + len(topics)
    sink = setter_start + len(setters)

    size = sink + 1

    capacity = [[0] * size for _ in range(size)]
    graph = [[] for _ in range(size)]

    def add_edge(u, v, cap):

        graph[u].append(v)
        graph[v].append(u)

        capacity[u][v] += cap

    # Source -> topics
    for i, topic in enumerate(topics):

        add_edge(
            source,
            topic_start + i,
            QUESTIONS_PER_TOPIC
        )

    # Topic -> setter
    for i, topic in enumerate(topics):

        topic_data = df[df["topic"] == topic]

        for j, setter in enumerate(setters):

            count = len(
                topic_data[topic_data["setter"] == setter]
            )

            if count > 0:

                add_edge(
                    topic_start + i,
                    setter_start + j,
                    min(count, QUESTIONS_PER_TOPIC)
                )

    # Setter -> sink
    for j, setter in enumerate(setters):

        add_edge(
            setter_start + j,
            sink,
            MAX_PER_SETTER
        )

    # Edmonds-Karp maximum flow
    total_flow = 0

    while True:

        parent = [-1] * size
        parent[source] = source

        queue = deque([source])

        while queue and parent[sink] == -1:

            u = queue.popleft()

            for v in graph[u]:

                if parent[v] == -1 and capacity[u][v] > 0:

                    parent[v] = u
                    queue.append(v)

                    if v == sink:
                        break

        if parent[sink] == -1:
            break

        flow = float("inf")
        v = sink

        while v != source:

            u = parent[v]
            flow = min(flow, capacity[u][v])
            v = u

        v = sink

        while v != source:

            u = parent[v]

            capacity[u][v] -= flow
            capacity[v][u] += flow

            v = u

        total_flow += flow

    required = len(topics) * QUESTIONS_PER_TOPIC

    if total_flow != required:

        raise ValueError(
            f"Setter distribution cannot satisfy requirements. "
            f"Maximum possible questions: {total_flow}/{required}. "
            f"Check setter distribution in your dataset."
        )

    # Recover topic-setter allocation
    allocation = defaultdict(dict)

    for i, topic in enumerate(topics):

        topic_node = topic_start + i

        for j, setter in enumerate(setters):

            setter_node = setter_start + j

            original = len(
                df[
                    (df["topic"] == topic) &
                    (df["setter"] == setter)
                ]
            )

            original = min(original, QUESTIONS_PER_TOPIC)

            used = original - capacity[topic_node][setter_node]

            if used > 0:
                allocation[topic][setter] = used

    return allocation


# ==========================================
# GENERATE ONE QUESTION PAPER
# ==========================================

def generate_one_paper(df, centre_id):

    rng = random.Random(MASTER_SEED + centre_id)

    allocation = calculate_allocation(df)

    selected = []

    for topic, setter_distribution in allocation.items():

        for setter, required_count in setter_distribution.items():

            candidates = df[
                (df["topic"] == topic) &
                (df["setter"] == setter)
            ]

            chosen_indices = rng.sample(
                list(candidates.index),
                required_count
            )

            selected.extend(
                df.loc[chosen_indices].to_dict("records")
            )

    paper = pd.DataFrame(selected)

    # Shuffle question order
    paper = paper.sample(
        frac=1,
        random_state=MASTER_SEED + centre_id
    ).reset_index(drop=True)

    paper.insert(
        0,
        "question_number",
        range(1, len(paper) + 1)
    )

    # ======================================
    # VALIDATION
    # ======================================

    assert len(paper) == 90
    assert paper["id"].nunique() == 90

    assert all(
        paper["topic"].value_counts().get(topic, 0) == 9
        for topic in df["topic"].unique()
    )

    assert paper["setter"].value_counts().max() <= 6

    # ======================================
    # SAVE PAPER
    # ======================================

    OUTPUT_DIR.mkdir(exist_ok=True)

    output_file = (
        OUTPUT_DIR /
        f"centre_{centre_id}_paper.csv"
    )

    paper.to_csv(output_file, index=False)

    print(
        f"CENTRE {centre_id}: GENERATED SUCCESSFULLY "
        f"({len(paper)} questions)"
    )

    return paper


# ==========================================
# GENERATE 500 PAPERS
# ==========================================

def generate_500_papers():

    df = load_questions()

    print("\nChecking setter distribution...")

    allocation = calculate_allocation(df)

    print("Setter allocation is valid.")

    generated = 0
    failed = []

    for centre_id in range(
        START_CENTRE,
        END_CENTRE + 1
    ):

        try:

            generate_one_paper(df, centre_id)
            generated += 1

        except Exception as e:

            failed.append((centre_id, str(e)))
            print(f"CENTRE {centre_id}: FAILED - {e}")

    print("\n========== GENERATION REPORT ==========")
    print("Total centres:", END_CENTRE - START_CENTRE + 1)
    print("Generated:", generated)
    print("Failed:", len(failed))
    print("Output:", OUTPUT_DIR.resolve())
    print("=======================================")

    if failed:
        print("\nFailed centres:", failed)

    return generated == END_CENTRE - START_CENTRE + 1


# ==========================================
# MAIN
# ==========================================

if __name__ == "__main__":

    generate_500_papers()
