
import hashlib
import json
from pathlib import Path

# Main generated papers folder
BASE = Path("generated_papers")

# Expected number of papers
EXPECTED_TOTAL = 500


def generate_hash(file_path):
    """Generate SHA-256 hash of the exact file bytes."""
    data = file_path.read_bytes()
    return hashlib.sha256(data).hexdigest()


def verify_folder(mode):
    """Verify all papers in online or offline folder."""

    folder = BASE / mode

    authentic = 0
    tampered = 0
    missing = 0

    print("\n====================================")
    print(f"       {mode.upper()} PAPER VERIFICATION")
    print("====================================")

    if not folder.exists():
        print("ERROR: Folder not found:", folder)
        return authentic, tampered, missing

    # Find all paper CSV files
    papers = sorted(folder.glob("centre_*.csv"))

    # Find all manifest JSON files
    manifests = sorted(folder.glob("centre_*_manifest.json"))

    # Create a set of centre IDs from manifests
    manifest_ids = {
        file.name.replace("centre_", "").replace(
            "_manifest.json", ""
        )
        for file in manifests
    }

    # Create a set of centre IDs from papers
    paper_ids = {
        file.stem.replace("centre_", "")
        for file in papers
    }

    # Check every manifest
    for manifest in manifests:

        centre_id = manifest.stem.replace(
            "centre_", ""
        ).replace("_manifest", "")

        paper = folder / f"centre_{centre_id}.csv"

        if not paper.exists():
            print(f"CENTRE {centre_id}: PAPER MISSING")
            missing += 1
            continue

        try:
            stored = json.loads(
                manifest.read_text(encoding="utf-8")
            )

            expected_hash = stored["h"]
            actual_hash = generate_hash(paper)

            if actual_hash == expected_hash:
                print(f"CENTRE {centre_id}: AUTHENTIC")
                authentic += 1

            else:
                print(f"CENTRE {centre_id}: TAMPERED")
                tampered += 1

        except (json.JSONDecodeError, KeyError, OSError) as error:
            print(
                f"CENTRE {centre_id}: "
                f"VERIFICATION ERROR - {error}"
            )
            missing += 1

    # Check for papers without manifests
    for centre_id in sorted(paper_ids - manifest_ids):
        print(f"CENTRE {centre_id}: MANIFEST MISSING")
        missing += 1

    print(f"\n{mode.upper()} SUMMARY")
    print("------------------------------------")
    print("Papers found:", len(papers))
    print("Manifests found:", len(manifests))
    print("Authentic:", authentic)
    print("Tampered:", tampered)
    print("Missing/Error:", missing)

    return authentic, tampered, missing


def verify_all_papers():
    """Verify both online and offline papers."""

    total_authentic = 0
    total_tampered = 0
    total_missing = 0

    print("\n====================================")
    print("   GHOST PAPER - BULK VERIFICATION")
    print("====================================")

    # Verify online papers
    online = verify_folder("online")

    # Verify offline papers
    offline = verify_folder("offline")

    # Combine both results
    total_authentic = online[0] + offline[0]
    total_tampered = online[1] + offline[1]
    total_missing = online[2] + offline[2]

    total_checked = (
        total_authentic + total_tampered + total_missing
    )

    print("\n====================================")
    print("         FINAL VERIFICATION")
    print("====================================")

    print("Total papers checked:", total_checked)
    print("Authentic papers:", total_authentic)
    print("Tampered papers:", total_tampered)
    print("Missing/Error papers:", total_missing)

    print("====================================")

    if (
        total_authentic == EXPECTED_TOTAL
        and total_tampered == 0
        and total_missing == 0
        and total_checked == EXPECTED_TOTAL
    ):
        print("SUCCESS: ALL 500 PAPERS VERIFIED!")
    else:
        print("WARNING: NOT ALL 500 PAPERS ARE VERIFIED!")

    print("====================================")


if __name__ == "__main__":
    verify_all_papers()
