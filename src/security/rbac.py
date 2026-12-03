"""Role-based access control (RBAC) dependencies for FastAPI."""

from __future__ import annotations

from collections.abc import Callable

from fastapi import Depends, Header, HTTPException, status

VALID_ROLES: frozenset[str] = frozenset({"employee", "it_support", "admin"})


def get_user_role(
    x_user_role: str | None = Header(default=None, alias="X-User-Role"),
) -> str:
    """Extract and validate the caller's role from the X-User-Role header.

    Note: This header-based mechanism is for local/assignment demonstration only.
    A production deployment must verify signed JWT/OIDC tokens from an identity
    provider and derive roles from validated claims.
    """
    if x_user_role is None or not x_user_role.strip():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing X-User-Role header. Expected one of: employee, it_support, admin.",
        )

    role = x_user_role.strip().lower()
    if role not in VALID_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Unknown role '{role}'. Expected one of: employee, it_support, admin.",
        )
    return role


def enforce_role(required_roles: list[str]) -> Callable[[str], str]:
    """FastAPI dependency factory enforcing that the caller holds an allowed role."""
    allowed = {r.strip().lower() for r in required_roles if r.strip()}

    def _dependency(role: str = Depends(get_user_role)) -> str:
        if role not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    f"Role '{role}' is not authorized for this endpoint. "
                    f"Required roles: {sorted(allowed)}."
                ),
            )
        return role

    return _dependency
