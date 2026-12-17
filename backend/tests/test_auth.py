import pytest

from auth import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_password_hash_is_salted_and_verifies():
    first = hash_password("a-long-safe-password-123")
    second = hash_password("a-long-safe-password-123")
    assert first != second
    assert verify_password("a-long-safe-password-123", first)
    assert not verify_password("wrong-password-123", first)


def test_password_length_is_validated():
    with pytest.raises(ValueError, match="12 and 128"):
        hash_password("short")


def test_access_token_round_trip():
    secret = "x" * 48
    token = create_access_token("user-1", "person@example.com", secret)
    payload = decode_access_token(token, secret)
    assert payload["sub"] == "user-1"
    assert payload["email"] == "person@example.com"


def test_access_token_rejects_tampering_and_wrong_secret():
    secret = "x" * 48
    token = create_access_token("user-1", "person@example.com", secret)
    with pytest.raises(ValueError, match="signature"):
        decode_access_token(token + "tampered", secret)
    with pytest.raises(ValueError):
        decode_access_token(token, "y" * 48)


def test_access_token_rejects_expired_tokens():
    token = create_access_token(
        "user-1",
        "person@example.com",
        "x" * 48,
        expires_in_seconds=-1,
    )
    with pytest.raises(ValueError, match="expired"):
        decode_access_token(token, "x" * 48)
