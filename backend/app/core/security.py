"""Password hashing (bcrypt) and access tokens (HS256 JWT) for NutriAI's own email + password auth."""
import time
import uuid
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from typing import Any, Deque, Dict, Tuple

import bcrypt
import jwt

from app.core.config import settings
from app.core.errors import AppException, UnauthorizedException

_ISSUER = "nutriai"
_ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    # bcrypt only uses the first 72 bytes; truncate explicitly so behaviour is deterministic.
    return bcrypt.hashpw(password.encode("utf-8")[:72], bcrypt.gensalt(rounds=12)).decode("utf-8")


def verify_password(password: str, password_hash: str | None) -> bool:
    if not password_hash:
        return False
    try:
        return bcrypt.checkpw(password.encode("utf-8")[:72], password_hash.encode("utf-8"))
    except ValueError:
        return False


def create_access_token(user_id: uuid.UUID, role: str) -> str:
    now = datetime.now(timezone.utc)
    payload: Dict[str, Any] = {
        "sub": str(user_id),
        "role": role,
        "iss": _ISSUER,
        "iat": now.timestamp(),  # sub-second, so a password change ends older sessions exactly
        "exp": now + timedelta(hours=settings.ACCESS_TOKEN_TTL_HOURS),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=_ALGORITHM)


def decode_access_token(token: str) -> Tuple[uuid.UUID, float]:
    """Returns (user id, issued-at timestamp)."""
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[_ALGORITHM], issuer=_ISSUER)
        return uuid.UUID(str(payload["sub"])), float(payload["iat"])
    except jwt.ExpiredSignatureError:
        raise UnauthorizedException("Your session has expired. Please sign in again.")
    except (jwt.PyJWTError, KeyError, ValueError):
        raise UnauthorizedException("Invalid authentication token.")


class RateLimiter:
    """Small in-process sliding-window limiter (per key). Good enough for a single-instance prototype."""

    def __init__(self, limit_per_minute: int):
        self.limit = limit_per_minute
        self.hits: Dict[str, Deque[float]] = defaultdict(deque)

    def check(self, key: str) -> None:
        now = time.monotonic()
        window = self.hits[key]
        while window and now - window[0] > 60:
            window.popleft()
        if len(window) >= self.limit:
            raise AppException(429, "RATE_LIMITED", "Too many attempts. Please wait a minute and try again.")
        window.append(now)


auth_rate_limiter = RateLimiter(settings.AUTH_RATE_LIMIT_PER_MINUTE)
