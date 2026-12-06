"""Password hashing (bcrypt) and JWT tokens: session tokens and one-purpose tokens (email check, reset)."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.config import get_settings


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8")[:72], bcrypt.gensalt(get_settings().bcrypt_rounds)).decode("ascii")


def verify_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8")[:72], hashed.encode("ascii"))
    except ValueError:
        return False


def _encode(payload: dict, minutes: int) -> str:
    s = get_settings()
    payload = {**payload, "exp": datetime.now(timezone.utc) + timedelta(minutes=minutes)}
    return jwt.encode(payload, s.jwt_secret, algorithm=s.jwt_algorithm)


def create_token(user_id: int, role: str, version: int = 0) -> str:
    """Session token; ``version`` must match utilisateur.version_jeton (seDeconnecter() bumps it)."""
    return _encode({"sub": str(user_id), "role": role, "v": version, "but": "session"},
                   get_settings().jwt_expire_minutes)


def decode_token(token: str) -> dict:
    s = get_settings()
    return jwt.decode(token, s.jwt_secret, algorithms=[s.jwt_algorithm])


def create_purpose_token(user_id: int, but: str, version: int, minutes: int = 60 * 24) -> str:
    """but: 'verification' (CU01) or 'reinitialisation' (CU03, CU17). One use: the version changes after."""
    return _encode({"sub": str(user_id), "but": but, "v": version}, minutes)


def decode_purpose_token(token: str, but: str) -> dict:
    payload = decode_token(token)
    if payload.get("but") != but:
        raise jwt.InvalidTokenError("wrong purpose")
    return payload
