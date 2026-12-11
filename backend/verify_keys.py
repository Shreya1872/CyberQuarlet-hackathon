
from pathlib import Path
from getpass import getpass

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.exceptions import InvalidSignature


# =====================================
# CONFIGURATION
# =====================================

BASE_DIR = Path(__file__).resolve().parent

PDF_DIR = BASE_DIR / "generated_papers" / "pdf"
SIGNATURE_DIR = PDF_DIR / "signatures"
KEYS_DIR = BASE_DIR / "keys"

PRIVATE_KEY_FILE = KEYS_DIR / "private_key.pem"
PUBLIC_KEY_FILE = KEYS_DIR / "public_key.pem"

EXPECTED_PAPERS = 500


# =====================================
# CREATE RSA KEYS IF NOT AVAILABLE
# =====================================

def setup_keys():

    KEYS_DIR.mkdir(parents=True, exist_ok=True)

    if PRIVATE_KEY_FILE.exists() and PUBLIC_KEY_FILE.exists():
        print("RSA keys already exist.")
        return

    if PRIVATE_KEY_FILE.exists() or PUBLIC_KEY_FILE.exists():
        raise RuntimeError(
            "Only one RSA key exists. Restore the matching key pair "
            "before continuing. Do not generate a replacement blindly."
        )

    print("Generating new RSA key pair...")

    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048
    )

    public_key = private_key.public_key()

    PRIVATE_KEY_FILE.write_bytes(
        private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption()
        )
    )

    PUBLIC_KEY_FILE.write_bytes(
        public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        )
    )

    print("RSA keys generated successfully.")


# =====================================
# LOAD KEYS
# =====================================

def load_private_key():

    key_data = PRIVATE_KEY_FILE.read_bytes()

    try:
        return serialization.load_pem_private_key(
            key_data,
            password=None
        )

    except TypeError:
        password = getpass("Enter private key password: ")

        return serialization.load_pem_private_key(
            key_data,
            password=password.encode()
        )


def load_public_key():

    return serialization.load_pem_public_key(
        PUBLIC_KEY_FILE.read_bytes()
    )


# =====================================
# SIGN ALL PDF PAPERS
# =====================================

def sign_all_pdfs():

    if not PDF_DIR.exists():
        raise FileNotFoundError(
            f"PDF folder not found: {PDF_DIR}"
        )

    private_key = load_private_key()

    SIGNATURE_DIR.mkdir(parents=True, exist_ok=True)

    papers = sorted(PDF_DIR.glob("*.pdf"))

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

    print("\nTotal PDFs:", len(papers))
    print("Successfully signed:", signed)

    return signed


# =====================================
# VERIFY ALL PDF PAPERS
# =====================================

def verify_all_papers():

    public_key = load_public_key()

    papers = sorted(PDF_DIR.glob("*.pdf"))

    authentic = 0
    tampered = 0
    missing = 0

    print("\n====================================")
    print("   GHOST PAPER - PDF VERIFICATION")
    print("====================================")

    for paper in papers:

        signature_file = SIGNATURE_DIR / (
            paper.stem + "_signature.bin"
        )

        if not signature_file.exists():
            print(f"{paper.name}: SIGNATURE MISSING")
            missing += 1
            continue

        try:
            public_key.verify(
                signature_file.read_bytes(),
                paper.read_bytes(),
                padding.PSS(
                    mgf=padding.MGF1(hashes.SHA256()),
                    salt_length=padding.PSS.MAX_LENGTH
                ),
                hashes.SHA256()
            )

            print(f"{paper.name}: AUTHENTIC")
            authentic += 1

        except InvalidSignature:
            print(f"{paper.name}: TAMPERED")
            tampered += 1

    total = len(papers)

    print("\n====================================")
    print("         FINAL VERIFICATION")
    print("====================================")

    print("Total PDFs:", total)
    print("Authentic:", authentic)
    print("Tampered:", tampered)
    print("Missing signatures:", missing)

    print("====================================")

    if (
        total == EXPECTED_PAPERS
        and authentic == EXPECTED_PAPERS
        and tampered == 0
        and missing == 0
    ):
        print("SUCCESS: ALL 500 PDFs VERIFIED!")
    else:
        print("WARNING: NOT ALL 500 PDFs ARE VERIFIED!")

    print("====================================")


# =====================================
# MAIN PROGRAM
# =====================================

if __name__ == "__main__":

    try:
        setup_keys()

        sign_all_pdfs()

        verify_all_papers()

    except Exception as error:
        print("\nERROR:", error)
