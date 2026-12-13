from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

import pyotp
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from cryptography.fernet import Fernet
from jose import JWTError, jwt

from app.core.config import get_settings

settings = get_settings()
_ph = PasswordHasher(time_cost=2, memory_cost=65536, parallelism=2)

COMMON_BREACHED_PASSWORDS = {
    "password1234",
    "123456789012",
    "qwerty123456",
    "admin1234567",
    "hotel1234567",
    "welcome12345",
    "letmein12345",
    "changeme1234",
}


def hash_password(password: str) -> str:
    return _ph.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return _ph.verify(hashed_password, plain_password)
    except VerifyMismatchError:
        return False
    except Exception:
        return False


def validate_password_policy(password: str, min_length: int | None = None) -> list[str]:
    """Validate password strength per BR-039."""
    errors: list[str] = []
    min_len = min_length or settings.MIN_PASSWORD_LENGTH
    if len(password) < min_len:
        errors.append(f"Password must be at least {min_len} characters long.")
    if not any(c.isupper() for c in password):
        errors.append("Password must include at least one uppercase letter.")
    if not any(c.islower() for c in password):
        errors.append("Password must include at least one lowercase letter.")
    if not any(c.isdigit() for c in password):
        errors.append("Password must include at least one digit.")
    if password.lower() in COMMON_BREACHED_PASSWORDS:
        errors.append("Password appears in a known breached password list.")
    return errors


def create_access_token(
    subject: str,
    session_id: str,
    realm: str = "staff",
    extra_claims: dict[str, Any] | None = None,
    expires_delta: timedelta | None = None,
) -> str:
    now = datetime.now(timezone.utc)
    expire = now + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    payload: dict[str, Any] = {
        "sub": subject,
        "sid": session_id,
        "realm": realm,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    if extra_claims:
        payload.update(extra_claims)
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> dict[str, Any]:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        if payload.get("type") != "access":
            raise JWTError("Invalid token type")
        return payload
    except JWTError as exc:
        raise ValueError("Invalid or expired token") from exc


def generate_opaque_token(nbytes: int = 32) -> str:
    return secrets.token_urlsafe(nbytes)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def generate_totp_secret() -> str:
    return pyotp.random_base32()


def get_totp_uri(secret: str, username: str, issuer: str = "HMS-BMC") -> str:
    return pyotp.TOTP(secret).provisioning_uri(name=username, issuer_name=issuer)


def verify_totp_code(secret: str, code: str) -> bool:
    totp = pyotp.TOTP(secret)
    return bool(totp.verify(code.strip(), valid_window=1))


def _get_fernet() -> Fernet:
    raw = settings.PII_ENCRYPTION_KEY.strip()
    if raw:
        key_bytes = raw.encode("utf-8")
    else:
        digest = hashlib.sha256(settings.SECRET_KEY.encode("utf-8")).digest()
        key_bytes = base64.urlsafe_b64encode(digest)
    return Fernet(key_bytes)


def encrypt_pii(plaintext: str) -> bytes:
    return _get_fernet().encrypt(plaintext.encode("utf-8"))


def decrypt_pii(ciphertext: bytes) -> str:
    return _get_fernet().decrypt(ciphertext).decode("utf-8")


def hash_pii(value: str) -> str:
    normalized = value.strip().upper()
    return hmac.new(
        settings.HMAC_KEY.encode("utf-8"),
        normalized.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def mask_id_number(value: str) -> str:
    clean = value.strip()
    if len(clean) <= 4:
        return "••••"
    return "•" * (len(clean) - 4) + clean[-4:]


def generate_booking_ref(length: int = 8) -> str:
    """Non-sequential unambiguous booking reference (FR-RES-008)."""
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return "".join(secrets.choice(alphabet) for _ in range(length))
