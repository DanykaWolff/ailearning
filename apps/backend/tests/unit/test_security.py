from app.core.security import create_access_token, decode_access_token, hash_password, verify_password


def test_password_hash_and_verify() -> None:
    hashed = hash_password("secret-password")

    assert hashed != "secret-password"
    assert verify_password("secret-password", hashed)
    assert not verify_password("wrong-password", hashed)


def test_jwt_round_trip() -> None:
    token = create_access_token(123)
    payload = decode_access_token(token)

    assert payload["sub"] == "123"
