"""
Audit Trail Routes
Provides access to audit logs and SAR reasoning trails.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Optional

from database.connection import get_db
from database.models import User, AuditLog, AuditTrailEntry
from auth.jwt_handler import get_current_user
from auth.rbac import require_permission, require_domain_access
from audit.trail import AuditTrailManager

router = APIRouter(prefix="/api/audit", tags=["Audit Trail"])


@router.get("/trail/{case_id}")
def get_case_audit_trail(
    case_id: str,
    current_user: User = Depends(require_permission("can_view_audit_trail")),
    db: Session = Depends(get_db),
):
    """
    Get the complete reasoning audit trail for a case.
    Shows step-by-step WHY the AI generated each part of the narrative.
    """
    audit = AuditTrailManager(db)
    trail = audit.get_case_trail(case_id)

    if not trail:
        return {"case_id": case_id, "trail": [], "message": "No audit trail entries found"}

    return {
        "case_id": case_id,
        "total_steps": len(trail),
        "trail": trail,
    }


@router.get("/logs/{case_id}")
def get_case_audit_logs(
    case_id: str,
    current_user: User = Depends(require_permission("can_view_audit_trail")),
    db: Session = Depends(get_db),
):
    """Get all action audit logs for a case."""
    audit = AuditTrailManager(db)
    logs = audit.get_case_audit_logs(case_id)
    return {"case_id": case_id, "total_logs": len(logs), "logs": logs}


@router.get("/narrative/{narrative_id}")
def get_narrative_reasoning(
    narrative_id: str,
    current_user: User = Depends(require_permission("can_view_audit_trail")),
    db: Session = Depends(get_db),
):
    """Get reasoning trail for a specific narrative version."""
    audit = AuditTrailManager(db)
    reasoning = audit.get_narrative_reasoning(narrative_id)
    return {"narrative_id": narrative_id, "reasoning_steps": reasoning}


@router.get("/user/{user_id}")
def get_user_audit_logs(
    user_id: str,
    limit: int = 50,
    current_user: User = Depends(require_permission("can_view_audit_trail")),
    db: Session = Depends(get_db),
):
    """Get recent audit logs for a specific user."""
    audit = AuditTrailManager(db)
    logs = audit.get_user_audit_logs(user_id, limit)
    return {"user_id": user_id, "total_logs": len(logs), "logs": logs}


@router.get("/domain/{domain}")
def get_domain_access_log(
    domain: str,
    limit: int = 100,
    current_user: User = Depends(require_domain_access("audit")),
    db: Session = Depends(get_db),
):
    """
    Get data access logs for a specific domain.
    Used to monitor for unauthorized cross-domain data access.
    """
    audit = AuditTrailManager(db)
    logs = audit.get_domain_access_log(domain, limit)
    return {
        "domain": domain,
        "total_logs": len(logs),
        "logs": logs,
        "note": "Monitor this log for unauthorized cross-domain access attempts"
    }


@router.get("/summary")
def get_audit_summary(
    current_user: User = Depends(require_permission("can_view_audit_trail")),
    db: Session = Depends(get_db),
):
    """Get a summary of audit activity."""
    from sqlalchemy import func
    from database.models import AuditAction

    total_logs = db.query(func.count(AuditLog.id)).scalar()
    total_trail_entries = db.query(func.count(AuditTrailEntry.id)).scalar()

    # Action breakdown
    action_counts = (
        db.query(AuditLog.action, func.count(AuditLog.id))
        .group_by(AuditLog.action)
        .all()
    )

    # Domain breakdown
    domain_counts = (
        db.query(AuditLog.domain, func.count(AuditLog.id))
        .filter(AuditLog.domain != None)
        .group_by(AuditLog.domain)
        .all()
    )

    return {
        "total_audit_logs": total_logs,
        "total_trail_entries": total_trail_entries,
        "actions": {a.value: c for a, c in action_counts},
        "domains": {d: c for d, c in domain_counts},
    }
