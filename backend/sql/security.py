import hashlib
import secrets

# encrypts passwords from plaintext using SHA-256 encryption
def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)

    password_hash = hashlib.sha256(
        (salt + password).encode("utf-8")
    ).hexdigest()

    return f"{salt}${password_hash}"

# decrypts the passwords for when they have to be checked against the plaintext version of them
def verify_password(password: str, stored_password: str) -> bool:
    salt, stored_hash = stored_password.split("$")

    password_hash = hashlib.sha256(
        (salt + password).encode("utf-8")
    ).hexdigest()

    return password_hash == stored_hash