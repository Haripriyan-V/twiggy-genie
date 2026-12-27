from __future__ import annotations

import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from passlib.context import CryptContext

from app.core.config import get_settings

_argon2 = PasswordHasher()
_bcrypt_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """Hash password using Argon2id."""
    return _argon2.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify password against Argon2 or legacy bcrypt hashes."""
    if not hashed_password:
        return False
    if hashed_password.startswith("$argon2"):
        try:
            return _argon2.verify(hashed_password, plain_password)
        except VerifyMismatchError:
            return False
    try:
        return _bcrypt_ctx.verify(plain_password, hashed_password)
    except Exception:
        return False


def create_access_token(
    subject: str,
    *,
    email: str = "",
    extra_claims: Optional[Dict[str, Any]] = None,
    expires_delta: Optional[timedelta] = None,
) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expire = now + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    jti = uuid.uuid4().hex
    payload: Dict[str, Any] = {
        "sub": subject,
        "jti": jti,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
        "iss": "twiggy-genie",
        "aud": "twiggy-genie-api",
    }
    if email:
        payload["email"] = email
    if extra_claims:
        payload.update(extra_claims)
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> Dict[str, Any]:
    settings = get_settings()
    return jwt.decode(
        token,
        settings.JWT_SECRET_KEY,
        algorithms=[settings.JWT_ALGORITHM],
        audience="twiggy-genie-api",
        issuer="twiggy-genie",
    )


def generate_confirmation_id() -> str:
    """Generate an unpredictable cryptographically secure confirmation ID."""
    return f"conf_{secrets.token_urlsafe(24)}"


def hash_payload(data: str) -> str:
    return hashlib.sha256(data.encode("utf-8")).hexdigest()
