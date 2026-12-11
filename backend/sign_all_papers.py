
import os
from pathlib import Path

from dotenv import load_dotenv
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")

PDF_DIR = BASE_DIR / "generated_papers" / "pdf"
SIGNATURE_DIR = PDF_DIR / "signatures"
KEYS_DIR = BASE_DIR / "keys"

PRIVATE_KEY_FILE = KEYS_DIR / "private_key.pem"


def sign_all_papers():

    SIGNATURE_DIR.mkdir(parents=True, exist_ok=True)

    # Get private key password
    password = os.getenv("PRIVATE_KEY_PASSWORD")

    if not password:
        raise RuntimeError(
            "PRIVATE_KEY_PASSWORD is missing from backend/.env"
        )

    # Check private key file
    if not PRIVATE_KEY_FILE.exists():
        raise FileNotFoundError("Private key file not found.")

    # Load encrypted private key
    private_key = serialization.load_pem_private_key(
        PRIVATE_KEY_FILE.read_bytes(),
        password=password.encode("utf-8")
    )

    papers = sorted(PDF_DIR.glob("*.pdf"))

    if not papers:
        raise RuntimeError("No PDF files found to sign.")

    signed = 0

    print("\n========== PDF SIGNING ==========")

    for paper in papers:

        signature = private_key.sign(
            paper.read_bytes(),
            padding.PSS(
                mgf=padding.MGF1(hashes.SHA256()),
                salt_length=padding.PSS.MAX_LENGTH
            ),
            hashes.SHA256()
        )

        signature_file = SIGNATURE_DIR / (
            paper.stem + "_signature.bin"
        )

        signature_file.write_bytes(signature)

        print(f"{paper.name}: SIGNED")
        signed += 1

    print("\n========== SIGNING REPORT ==========")
    print("Total PDFs:", len(papers))
    print("Successfully signed:", signed)
    print("===================================")

    return signed


if __name__ == "__main__":

    try:
        sign_all_papers()
    except Exception as error:
        print("Signing error:", error)
