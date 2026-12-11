
import os
from pathlib import Path

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding

BASE_DIR = Path(__file__).resolve().parent
PDF_DIR = BASE_DIR / "generated_papers" / "pdf"
SIGNATURE_DIR = PDF_DIR / "signatures"
KEYS_DIR = BASE_DIR / "keys"


def sign_all_papers():
    SIGNATURE_DIR.mkdir(parents=True, exist_ok=True)

   private_key = serialization.load_pem_private_key(
    (KEYS_DIR / "private_key.pem").read_bytes(),
    password=None
)
    papers = sorted(PDF_DIR.glob("*.pdf"))

    if not papers:
        raise RuntimeError("No PDF files found to sign.")

    signed = 0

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
    sign_all_papers()
