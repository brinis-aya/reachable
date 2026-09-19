"""Token encryption and session-JWT helpers.

GitHub access tokens must never be stored in plaintext or returned to the
frontend. This module is the single place that touches the encryption key.
"""
from datetime import datetime, timedelta, timezone

import jwt
from cryptography.fernet import Fernet, InvalidToken

from app.core.config import get_settings


def _fernet() -> Fernet:
    settings = get_settings()
    return Fernet(settings.token_encryption_key.encode())


def encrypt_token(plaintext: str) -> str:
    return _fernet().encrypt(plaintext.encode()).decode()


def decrypt_token(ciphertext: str) -> str:
    try:
        return _fernet().decrypt(ciphertext.encode()).decode()
    except InvalidToken as exc:
        raise ValueError("Unable to decrypt stored token") from exc


def create_session_token(user_id: int) -> str:
    settings = get_settings()
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=settings.session_token_expire_minutes)
    payload = {"sub": str(user_id), "exp": expires_at}
    return jwt.encode(payload, settings.session_secret_key, algorithm="HS256")


def decode_session_token(token: str) -> int:
    settings = get_settings()
    payload = jwt.decode(token, settings.session_secret_key, algorithms=["HS256"])
    return int(payload["sub"])
