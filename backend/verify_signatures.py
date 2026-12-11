
from pathlib import Path

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.exceptions import InvalidSignature


# --------------------------------
# CONFIGURATION
# --------------------------------

BASE = Path("generated_papers")
KEYS = Path("keys")

EXPECTED_TOTAL = 500

MODES = ["online", "offline"]


# --------------------------------
# LOAD PUBLIC KEY
# --------------------------------

public_key_path = KEYS / "public_key.pem"

if not public_key_path.exists():
    raise FileNotFoundError(
        "Public key not found: keys/public_key.pem"
    )

public_key = serialization.load_pem_public_key(
    public_key_path.read_bytes()
)


# --------------------------------
# VERIFY ONE PAPER
# --------------------------------

def verify_paper(paper):

    signature_file = paper.with_name(
        paper.stem + "_signature.bin"
    )

    if not signature_file.exists():
        print(f"{paper.stem}: SIGNATURE MISSING")
        return "missing"

    try:
        signature = signature_file.read_bytes()
        paper_data = paper.read_bytes()

        public_key.verify(
            signature,
            paper_data,
            padding.PSS(
                mgf=padding.MGF1(hashes.SHA256()),
                salt_length=padding.PSS.MAX_LENGTH
            ),
            hashes.SHA256()
        )

        print(f"{paper.stem}: AUTHENTIC")
        return "authentic"

    except InvalidSignature:
        print(f"{paper.stem}: TAMPERED")
        return "tampered"

    except OSError as error:
        print(f"{paper.stem}: VERIFICATION ERROR - {error}")
        return "missing"


# --------------------------------
# VERIFY ALL CENTRES
# --------------------------------

def verify_all_papers():

    total = 0
    authentic = 0
    tampered = 0
    missing = 0

    print("\n====================================")
    print("    GHOST PAPER - RSA VERIFICATION")
    print("====================================")

    for mode in MODES:

        folder = BASE / mode

        print(f"\n========== {mode.upper()} PAPERS ==========")

        if not folder.exists():
            print("ERROR: Folder not found:", folder)
            continue

        papers = sorted(folder.glob("centre_*.csv"))

        print("Papers found:", len(papers))

        for paper in papers:

            total += 1

            result = verify_paper(paper)

            if result == "authentic":
                authentic += 1

            elif result == "tampered":
                tampered += 1

            else:
                missing += 1

    # --------------------------------
    # FINAL REPORT
    # --------------------------------

    print("\n====================================")
    print("          FINAL REPORT")
    print("====================================")

    print("Total papers:", total)
    print("Authentic:", authentic)
    print("Tampered:", tampered)
    print("Missing signatures/errors:", missing)

    print("====================================")

    if (
        total == EXPECTED_TOTAL
        and authentic == EXPECTED_TOTAL
        and tampered == 0
        and missing == 0
    ):
        print("SUCCESS: ALL 500 PAPERS VERIFIED!")
    else:
        print("WARNING: NOT ALL 500 PAPERS ARE VERIFIED!")

    print("====================================")


# --------------------------------
# MAIN
# --------------------------------

if __name__ == "__main__":
    verify_all_papers()
