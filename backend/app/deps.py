from __future__ import annotations

from dataclasses import dataclass

from fastapi import Depends, Header, HTTPException, Request
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database.session import get_db
from app.models import ApiKey, User, utcnow
from app.security import decode_token, hash_api_key

ROLES = ("governance_manager", "app_owner", "reviewer", "auditor", "operator")

ROLE_PERMS = {
    "governance_manager": {"read", "analyze", "review", "policy", "keys", "audit"},
    "app_owner": {"read", "analyze", "policy", "audit"},
    "reviewer": {"read", "analyze", "review"},
    "auditor": {"read", "audit"},
    "operator": {"analyze"},
}


@dataclass
class Principal:
    user_id: int | None
    email: str
    role: str
    org_id: int
    name: str = ""
    via: str = "jwt"

    def can(self, perm: str) -> bool:
        return perm in ROLE_PERMS.get(self.role, set())


def _user_principal(user: User, via: str = "jwt") -> Principal:
    return Principal(
        user_id=user.id,
        email=user.email,
        role=user.role,
        org_id=user.org_id,
        name=user.name,
        via=via,
    )


def get_principal(
    request: Request,
    db: Session = Depends(get_db),
    authorization: str | None = Header(default=None),
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
) -> Principal:
    settings = get_settings()
    if x_api_key:
        hashed = hash_api_key(x_api_key)
        key = db.query(ApiKey).filter(ApiKey.key_hash == hashed, ApiKey.is_active.is_(True)).first()
        if not key:
            raise HTTPException(401, "Invalid API key")
        key.last_used_at = utcnow()
        db.commit()
        return Principal(user_id=None, email=f"apikey:{key.prefix}", role=key.role, org_id=key.org_id, name=key.name, via="api_key")

    token = None
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization.split(" ", 1)[1]
    if not token:
        token = request.cookies.get("cp_session")
    if token:
        payload = decode_token(token)
        if not payload:
            raise HTTPException(401, "Invalid or expired session")
        user = db.query(User).filter(User.id == int(payload["sub"]), User.is_active.is_(True)).first()
        if not user:
            raise HTTPException(401, "User not found")
        return _user_principal(user)

    if not settings.auth_required:
        user = db.query(User).filter(User.role == "governance_manager").first() or db.query(User).first()
        if not user:
            raise HTTPException(503, "No users seeded")
        return _user_principal(user, via="auth_disabled")

    raise HTTPException(401, "Authentication required")


def require_perm(perm: str):
    def _dep(principal: Principal = Depends(get_principal)) -> Principal:
        if not principal.can(perm):
            raise HTTPException(403, f"Role '{principal.role}' cannot perform '{perm}'")
        return principal

    return _dep
