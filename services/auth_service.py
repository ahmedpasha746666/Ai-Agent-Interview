"""
Local account authentication.

- Passwords: scrypt (Python standard library) with a
  random salt per user.
- Tokens: HMAC-SHA256 signed, expiring access tokens
  (JWT-like, no extra dependency).
- Isolation: each candidate session is owned by one
  account; everything derived from a session (plans,
  interviews, evaluations, reports) inherits that owner.
"""

import base64
import hashlib
import hmac
import json
import re
import secrets
import time

from uuid import UUID, uuid4

from sqlalchemy import func, select

from config import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    AUTH_SECRET_KEY,
    EXTRACTED_PROFILES_DIR
)

from database.connection import get_db
from database.models import CandidateOwner, User


EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

SCRYPT_N = 2 ** 14
SCRYPT_R = 8
SCRYPT_P = 1


class AuthError(Exception):

    """Invalid credentials or token."""


class AccessDeniedError(Exception):

    """The account does not own the requested resource."""


# ==========================================
# Password Hashing
# ==========================================

def hash_password(password: str) -> str:

    salt = secrets.token_bytes(16)

    digest = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=SCRYPT_N,
        r=SCRYPT_R,
        p=SCRYPT_P,
        dklen=32
    )

    return "scrypt${}${}${}${}${}".format(
        SCRYPT_N,
        SCRYPT_R,
        SCRYPT_P,
        base64.b64encode(salt).decode(),
        base64.b64encode(digest).decode()
    )


def verify_password(password: str, stored: str) -> bool:

    try:

        _, n, r, p, salt, digest = stored.split("$")

        expected = base64.b64decode(digest)

        actual = hashlib.scrypt(
            password.encode("utf-8"),
            salt=base64.b64decode(salt),
            n=int(n),
            r=int(r),
            p=int(p),
            dklen=len(expected)
        )

        return hmac.compare_digest(actual, expected)

    except (ValueError, TypeError):

        return False


def validate_password(password: str):

    if len(password) < 8:

        raise ValueError(
            "Password must be at least 8 characters."
        )

    if len(password) > 128:

        raise ValueError("Password is too long.")

    if not (
        re.search(r"[A-Za-z]", password)
        and re.search(r"\d", password)
    ):
        raise ValueError(
            "Password must contain letters and numbers."
        )


# ==========================================
# Signed Tokens
# ==========================================

def _b64(data: bytes) -> str:

    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _unb64(text: str) -> bytes:

    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _sign(payload: str) -> str:

    return _b64(
        hmac.new(
            AUTH_SECRET_KEY.encode("utf-8"),
            payload.encode("ascii"),
            hashlib.sha256
        ).digest()
    )


def create_token(user_id: str) -> tuple[str, int]:

    expires_at = int(time.time()) + ACCESS_TOKEN_EXPIRE_MINUTES * 60

    payload = _b64(json.dumps(
        {"sub": user_id, "exp": expires_at, "typ": "access"},
        separators=(",", ":")
    ).encode("utf-8"))

    return f"{payload}.{_sign(payload)}", expires_at


def verify_token(token: str) -> str:

    try:

        payload, signature = token.split(".")

    except ValueError as error:

        raise AuthError("Invalid token.") from error

    if not hmac.compare_digest(signature, _sign(payload)):

        raise AuthError("Invalid token.")

    try:

        data = json.loads(_unb64(payload))

    except ValueError as error:

        raise AuthError("Invalid token.") from error

    if data.get("typ") != "access":

        raise AuthError("Invalid token.")

    if int(data.get("exp", 0)) < time.time():

        raise AuthError("Session expired. Please sign in again.")

    return str(data["sub"])


# ==========================================
# Accounts
# ==========================================

def serialize_user(user: User) -> dict:

    return {
        "user_id": user.user_id,
        "email": user.email,
        "name": user.name,
        "created_at": user.created_at
    }


def count_users() -> int:

    with get_db() as db:

        return db.scalar(select(func.count()).select_from(User)) or 0


def register_user(name: str, email: str, password: str) -> dict:

    name = name.strip()

    email = email.strip().lower()

    if not 1 <= len(name) <= 120:

        raise ValueError("Name is required.")

    if not EMAIL_PATTERN.match(email) or len(email) > 255:

        raise ValueError("Enter a valid email address.")

    validate_password(password)

    with get_db() as db:

        if db.scalar(select(User).where(User.email == email)):

            raise ValueError("An account with this email already exists.")

        is_first = not db.scalar(select(func.count()).select_from(User))

        user = User(
            user_id=str(uuid4()),
            email=email,
            name=name,
            password_hash=hash_password(password)
        )

        db.add(user)

        db.flush()

        result = serialize_user(user)

    # Data created before accounts existed belongs to
    # the first account.

    if is_first:

        claim_unowned_sessions(result["user_id"])

    return result


def authenticate(email: str, password: str) -> dict:

    email = email.strip().lower()

    with get_db() as db:

        user = db.scalar(select(User).where(User.email == email))

        if user is None:

            # Equalize timing with a real check.

            verify_password(password, hash_password("timing-guard-1"))

            raise AuthError("Incorrect email or password.")

        if not verify_password(password, user.password_hash):

            raise AuthError("Incorrect email or password.")

        return serialize_user(user)


def get_user(user_id: str) -> dict | None:

    with get_db() as db:

        user = db.get(User, user_id)

        return serialize_user(user) if user else None


def change_password(user_id: str, current: str, new: str):

    validate_password(new)

    with get_db() as db:

        user = db.get(User, user_id)

        if user is None or not verify_password(current, user.password_hash):

            raise AuthError("Current password is incorrect.")

        user.password_hash = hash_password(new)


# ==========================================
# Ownership
# ==========================================

def assign_session(session_id: str, user_id: str):

    session_id = str(UUID(session_id))

    with get_db() as db:

        existing = db.get(CandidateOwner, session_id)

        if existing is not None and existing.user_id != user_id:

            raise AccessDeniedError("Session belongs to another account.")

        if existing is None:

            db.add(CandidateOwner(session_id=session_id, user_id=user_id))


def owner_of(session_id: str) -> str | None:

    with get_db() as db:

        record = db.get(CandidateOwner, str(session_id))

        return record.user_id if record else None


def owned_session_ids(user_id: str) -> set[str]:

    with get_db() as db:

        return set(db.scalars(
            select(CandidateOwner.session_id)
            .where(CandidateOwner.user_id == user_id)
        ).all())


def require_session_owner(session_id: str, user_id: str):

    try:

        session_id = str(UUID(str(session_id)))

    except ValueError as error:

        raise ValueError("Invalid session ID.") from error

    # Not found and not owned look the same to the caller,
    # so other accounts' IDs cannot be probed.

    if owner_of(session_id) != user_id:

        raise AccessDeniedError("Candidate session not found.")


def claim_unowned_sessions(user_id: str) -> int:

    """Assign every candidate session without an owner."""

    claimed = 0

    if not EXTRACTED_PROFILES_DIR.exists():

        return 0

    for directory in EXTRACTED_PROFILES_DIR.iterdir():

        if not directory.is_dir():

            continue

        try:

            session_id = str(UUID(directory.name))

        except ValueError:

            continue

        if owner_of(session_id) is None:

            assign_session(session_id, user_id)

            claimed += 1

    return claimed
