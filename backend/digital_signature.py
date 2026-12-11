
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import hashes, serialization
from pathlib import Path
from getpass import getpass

KEYS = Path(__file__).resolve().parent / "keys"
KEYS.mkdir(exist_ok=True)

# Generate RSA keys
private_key = rsa.generate_private_key(
    public_exponent=65537,
    key_size=2048
)

public_key = private_key.public_key()

# Ask for password
password = getpass("Enter password to protect private key: ")
confirm_password = getpass("Confirm password: ")

if password != confirm_password:
    raise ValueError("Passwords do not match!")

if not password:
    raise ValueError("Password cannot be empty!")

# Save encrypted private key
(KEYS / "private_key.pem").write_bytes(
    private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.BestAvailableEncryption(
            password.encode("utf-8")
        )
    )
)

# Save public key (public key does not need encryption)
(KEYS / "public_key.pem").write_bytes(
    public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo
    )
)

from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives import hashes, serialization
from pathlib import Path

KEYS = Path("keys")
KEYS.mkdir(exist_ok=True)

# Generate RSA keys
private_key = rsa.generate_private_key(
    public_exponent=65537,
    key_size=2048
)

public_key = private_key.public_key()

# Save private key
(KEYS / "private_key.pem").write_bytes(
    private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.BestAvailableEncryption(password.encode("utf-8"))
    )
)
from getpass import getpass

password = getpass("Create a password for your private key: ")
# Save public key
(KEYS / "public_key.pem").write_bytes(
    public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo
    )
)

print("RSA DIGITAL SIGNATURE KEYS GENERATED!")

print("RSA KEYS GENERATED SUCCESSFULLY!")
print("Private key encrypted with password protection.")
print("Public key saved successfully.")
