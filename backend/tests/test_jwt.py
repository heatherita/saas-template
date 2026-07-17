import pytest
from datetime import timedelta
from utils.jwt import create_access_token, create_refresh_token, decode_token

# Dummy payload
TEST_DATA = {"sub": "testuser"}

def test_create_access_token_and_decode():
    token = create_access_token(TEST_DATA)
    decoded = decode_token(token)
    assert decoded is not None
    assert decoded["sub"] == "testuser"
    assert "exp" in decoded

def test_create_access_token_with_expiry():
    delta = timedelta(minutes=1)
    token = create_access_token(TEST_DATA, expires_delta=delta)
    decoded = decode_token(token)
    assert decoded is not None
    assert decoded["sub"] == "testuser"

def test_create_refresh_token_and_decode():
    token = create_refresh_token(TEST_DATA)
    decoded = decode_token(token)
    assert decoded is not None
    assert decoded["sub"] == "testuser"
    assert "exp" in decoded

def test_decode_invalid_token_returns_none():
    bad_token = "this.is.not.valid"
    decoded = decode_token(bad_token)
    assert decoded is None
