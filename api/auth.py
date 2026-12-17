import threading
import time

from collections import defaultdict, deque

from fastapi import APIRouter, Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field

from config import ALLOW_REGISTRATION

from services import auth_service
from services.auth_service import AuthError


bearer = HTTPBearer(auto_error=False)


class TooManyAttemptsError(Exception):

    """Login attempts are temporarily blocked."""


# ==========================================
# Current User Dependency
# ==========================================

def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer)
) -> dict:

    if credentials is None or credentials.scheme.lower() != "bearer":

        raise AuthError("Sign in to continue.")

    user_id = auth_service.verify_token(credentials.credentials)

    user = auth_service.get_user(user_id)

    if user is None:

        raise AuthError("Account no longer exists.")

    return user


CurrentUser = Depends(get_current_user)


# ==========================================
# Login Throttling
# ==========================================

MAX_FAILURES = 5

WINDOW_SECONDS = 300

_failures: dict[str, deque] = defaultdict(deque)

_failures_lock = threading.Lock()


def _throttle_key(request: Request, email: str) -> str:

    host = request.client.host if request.client else "unknown"

    return f"{host}|{email.strip().lower()}"


def _check_throttle(key: str):

    now = time.monotonic()

    with _failures_lock:

        attempts = _failures[key]

        while attempts and now - attempts[0] > WINDOW_SECONDS:

            attempts.popleft()

        if len(attempts) >= MAX_FAILURES:

            raise TooManyAttemptsError(
                "Too many failed sign-in attempts. "
                "Try again in a few minutes."
            )


def _record_failure(key: str):

    with _failures_lock:

        _failures[key].append(time.monotonic())


def _clear_failures(key: str):

    with _failures_lock:

        _failures.pop(key, None)


# ==========================================
# Schemas
# ==========================================

class RegisterRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=120)

    email: str = Field(min_length=3, max_length=255)

    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    email: str = Field(min_length=3, max_length=255)

    password: str = Field(min_length=1, max_length=128)


class ChangePasswordRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    current_password: str = Field(min_length=1, max_length=128)

    new_password: str = Field(min_length=8, max_length=128)


def token_response(user: dict) -> dict:

    token, expires_at = auth_service.create_token(user["user_id"])

    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_at": expires_at,
        "user": user
    }


# ==========================================
# Routes
# ==========================================

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.get("/status", summary="Whether sign-up is available")
def auth_status():

    has_users = auth_service.count_users() > 0

    return {
        "registration_open": ALLOW_REGISTRATION or not has_users,
        "has_users": has_users
    }


@router.post("/register", status_code=201, summary="Create an account")
def register(request: RegisterRequest):

    # The very first account can always be created.

    if not ALLOW_REGISTRATION and auth_service.count_users() > 0:

        raise PermissionError("Registration is disabled.")

    user = auth_service.register_user(
        request.name,
        request.email,
        request.password
    )

    return token_response(user)


@router.post("/login", summary="Sign in")
def login(request: LoginRequest, http_request: Request):

    key = _throttle_key(http_request, request.email)

    _check_throttle(key)

    try:

        user = auth_service.authenticate(request.email, request.password)

    except AuthError:

        _record_failure(key)

        raise

    _clear_failures(key)

    return token_response(user)


@router.get("/me", summary="Current account")
def me(user: dict = CurrentUser):

    return user


@router.post("/refresh", summary="Issue a fresh access token")
def refresh(user: dict = CurrentUser):

    return token_response(user)


@router.post("/change-password", summary="Change password")
def change_password(
    request: ChangePasswordRequest,
    user: dict = CurrentUser
):

    auth_service.change_password(
        user["user_id"],
        request.current_password,
        request.new_password
    )

    return {"changed": True}
