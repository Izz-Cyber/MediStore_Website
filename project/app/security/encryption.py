from cryptography.fernet import Fernet, InvalidToken
from flask import current_app


def _fernet():
    key = current_app.config["ENCRYPTION_KEY"]
    return Fernet(key.encode() if isinstance(key, str) else key)


def encrypt_text(value):
    return _fernet().encrypt(value.encode("utf-8"))


def decrypt_text(value):
    try:
        return _fernet().decrypt(value).decode("utf-8")
    except InvalidToken:
        return "[unavailable]"
