import pytest

from app.core.security import (
    create_session_token,
    decode_session_token,
    decrypt_token,
    encrypt_token,
)


def test_token_encryption_roundtrip():
    ciphertext = encrypt_token("gho_supersecrettoken")
    assert ciphertext != "gho_supersecrettoken"
    assert decrypt_token(ciphertext) == "gho_supersecrettoken"


def test_decrypt_rejects_garbage():
    with pytest.raises(ValueError):
        decrypt_token("not-a-valid-fernet-token")


def test_session_token_roundtrip():
    token = create_session_token(user_id=42)
    assert decode_session_token(token) == 42
