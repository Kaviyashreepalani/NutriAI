import uuid
from typing import Any, Callable, Dict, List, Optional

from fastapi import Depends, Header, Request
from sqlalchemy.ext.asyncio import AsyncSession

import app.db.models as models
from app.core.errors import ForbiddenException, NotFoundException, UnauthorizedException
from app.core.security import decode_access_token
from app.db.session import get_db


async def get_current_user(
    authorization: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_db),
) -> models.User:
    """Resolves the signed-in user from a NutriAI access token (Authorization: Bearer <jwt>)."""
    if not authorization:
        raise UnauthorizedException("Please sign in to continue.")
    parts = authorization.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise UnauthorizedException("Invalid authorization header.")
    user_id = decode_access_token(parts[1])
    user = await db.get(models.User, user_id)
    if not user or user.deleted_at is not None:
        raise UnauthorizedException("Account not found. Please sign in again.")
    if user.status != "active":
        raise ForbiddenException("This account is inactive.")
    return user


def require_role(allowed_roles: List[str]) -> Callable:
    async def role_checker(current_user: models.User = Depends(get_current_user)) -> models.User:
        if current_user.role not in allowed_roles:
            raise ForbiddenException("You do not have permission for this action.")
        return current_user

    return role_checker


async def get_owned(db: AsyncSession, model: Any, obj_id: uuid.UUID, user: models.User, label: str, owner_field: str = "user_id") -> Any:
    """Fetch a row and enforce ownership. Other users' rows look exactly like missing rows (404), so IDs can't be probed.
    Health data is strictly private: no role (not even admin) reads another user's records through user endpoints."""
    obj = await db.get(model, obj_id)
    if obj is None or getattr(obj, "deleted_at", None) is not None or str(getattr(obj, owner_field)) != str(user.id):
        raise NotFoundException(label, obj_id)
    return obj


def client_ip(request: Request) -> str:
    fwd = request.headers.get("x-forwarded-for")
    return (fwd.split(",")[0].strip() if fwd else (request.client.host if request.client else "unknown"))


async def log_audit_event(
    db: AsyncSession,
    user_id: Optional[uuid.UUID],
    action: str,
    resource_type: str,
    resource_id: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None,
    ip_address: Optional[str] = None,
    commit: bool = True,
) -> None:
    db.add(models.AuditLog(user_id=user_id, action=action, resource_type=resource_type, resource_id=resource_id,
                           details=details or {}, ip_address=ip_address))
    if commit:
        await db.commit()
