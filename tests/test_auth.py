from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi import HTTPException

from backend.app.auth import (
    hash_password,
    verify_password,
    create_access_token,
    verify_access_token,
    SECRET_KEY,
    ALGORITHM,
)


def test_password_hash_is_not_plain_text():
    password = "test-password-123"
    hashed = hash_password(password)

    assert hashed != password
    assert verify_password(password, hashed)


def test_correct_password_verification():
    hashed = hash_password("correct-password")

    assert verify_password("correct-password", hashed) is True


def test_incorrect_password_verification():
    hashed = hash_password("correct-password")

    assert verify_password("wrong-password", hashed) is False


def test_create_access_token():
    token = create_access_token({"sub": "shreya"})

    payload = jwt.decode(
        token,
        SECRET_KEY,
        algorithms=[ALGORITHM]
    )

    assert payload["sub"] == "shreya"
    assert "exp" in payload


def test_verify_valid_access_token():
    token = create_access_token({"sub": "shreya"})

    payload = verify_access_token(token)

    assert payload["sub"] == "shreya"


def test_reject_invalid_access_token():
    with pytest.raises(HTTPException) as error:
        verify_access_token("invalid.token.value")

    assert error.value.status_code == 401


def test_reject_expired_access_token():
    expired_token = jwt.encode(
        {
            "sub": "shreya",
            "exp": datetime.now(timezone.utc) - timedelta(minutes=5)
        },
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    with pytest.raises(HTTPException) as error:
        verify_access_token(expired_token)

    assert error.value.status_code == 401
