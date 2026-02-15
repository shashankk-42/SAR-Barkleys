"""
Role-Based Access Control (RBAC)

Enforces access control based on user roles and domain boundaries.

Role Hierarchy:
  ADMIN > COMPLIANCE_OFFICER > SENIOR_ANALYST > ANALYST > AUDITOR

Domain Isolation:
  Each data domain (customer, transaction, case, audit) has access rules.
  Users can only access domains listed in their allowed_domains field.
  This prevents data leakage across domain boundaries.
"""
from functools import wraps
from typing import Callable
from fastapi import HTTPException, status, Depends
from sqlalchemy.orm import Session

from database.models import User, UserRole, AuditAction
from database.connection import get_db
from auth.jwt_handler import get_current_user
from audit.trail import AuditTrailManager


# ════════════════════════════════════════════════════════════
# Role Permissions Matrix
# ════════════════════════════════════════════════════════════

ROLE_PERMISSIONS = {
    UserRole.ADMIN: {
        "can_generate_narrative": True,
        "can_edit_narrative": True,
        "can_approve_narrative": True,
        "can_view_audit_trail": True,
        "can_manage_users": True,
        "can_manage_cases": True,
        "can_view_all_cases": True,
        "can_view_alerts": True,
        "can_export_data": True,
    },
    UserRole.COMPLIANCE_OFFICER: {
        "can_generate_narrative": True,
        "can_edit_narrative": True,
        "can_approve_narrative": True,
        "can_view_audit_trail": True,
        "can_manage_users": False,
        "can_manage_cases": True,
        "can_view_all_cases": True,
        "can_view_alerts": True,
        "can_export_data": True,
    },
    UserRole.SENIOR_ANALYST: {
        "can_generate_narrative": True,
        "can_edit_narrative": True,
        "can_approve_narrative": True,
        "can_view_audit_trail": True,
        "can_manage_users": False,
        "can_manage_cases": True,
        "can_view_all_cases": True,
        "can_view_alerts": True,
        "can_export_data": False,
    },
    UserRole.ANALYST: {
        "can_generate_narrative": True,
        "can_edit_narrative": True,
        "can_approve_narrative": False,
        "can_view_audit_trail": False,
        "can_manage_users": False,
        "can_manage_cases": False,
        "can_view_all_cases": False,
        "can_view_alerts": True,
        "can_export_data": False,
    },
    UserRole.AUDITOR: {
        "can_generate_narrative": False,
        "can_edit_narrative": False,
        "can_approve_narrative": False,
        "can_view_audit_trail": True,
        "can_manage_users": False,
        "can_manage_cases": False,
        "can_view_all_cases": True,
        "can_view_alerts": True,
        "can_export_data": True,
    },
}


def check_permission(user: User, permission: str) -> bool:
    """Check if a user's role has a specific permission."""
    role_perms = ROLE_PERMISSIONS.get(user.role, {})
    return role_perms.get(permission, False)


def require_permission(permission: str):
    """FastAPI dependency factory: require a specific permission."""
    def dependency(
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> User:
        if not check_permission(current_user, permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions: requires '{permission}'"
            )
        return current_user
    return dependency


def require_domain_access(domain: str):
    """
    FastAPI dependency factory: require access to a specific data domain.
    Prevents data leakage across domain boundaries.
    """
    def dependency(
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> User:
        allowed = current_user.allowed_domains or []
        if domain not in allowed and current_user.role != UserRole.ADMIN:
            # Log attempted unauthorized domain access
            audit = AuditTrailManager(db)
            audit.log_action(
                user_id=current_user.id,
                action=AuditAction.DATA_ACCESSED,
                description=f"BLOCKED: User {current_user.username} attempted to access domain '{domain}' without authorization",
                domain=domain,
            )
            db.commit()

            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied: you do not have access to the '{domain}' domain"
            )
        return current_user
    return dependency


def require_roles(*roles: UserRole):
    """FastAPI dependency factory: require one of the specified roles."""
    def dependency(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requires one of roles: {[r.value for r in roles]}"
            )
        return current_user
    return dependency
