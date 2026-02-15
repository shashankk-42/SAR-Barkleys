"""
Case Management Routes
CRUD operations for SAR cases and related data.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional

from database.connection import get_db
from database.models import (
    User, UserRole, SARCase, SARCaseAlert, TransactionAlert,
    Customer, CustomerKYC, Account, Transaction,
    CaseStatus, AlertSeverity, AuditAction
)
from auth.jwt_handler import get_current_user
from auth.rbac import require_permission, require_domain_access
from audit.trail import AuditTrailManager

router = APIRouter(prefix="/api/cases", tags=["Case Management"])


@router.get("/")
def list_cases(
    status: Optional[str] = None,
    priority: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List SAR cases, filtered by analyst assignment or role."""
    query = db.query(SARCase)

    # Analysts see only their assigned cases
    from auth.rbac import check_permission
    if not check_permission(current_user, "can_view_all_cases"):
        query = query.filter(SARCase.assigned_analyst_id == current_user.id)

    if status:
        try:
            query = query.filter(SARCase.status == CaseStatus(status))
        except ValueError:
            pass

    if priority:
        try:
            query = query.filter(SARCase.priority == AlertSeverity(priority))
        except ValueError:
            pass

    cases = query.order_by(SARCase.created_at.desc()).all()

    return [
        {
            "id": c.id,
            "case_number": c.case_number,
            "title": c.title,
            "status": c.status.value,
            "priority": c.priority.value if c.priority else "medium",
            "customer_id": c.customer_id,
            "assigned_analyst_id": c.assigned_analyst_id,
            "filing_deadline": str(c.filing_deadline) if c.filing_deadline else None,
            "hosting_environment": c.hosting_environment,
            "created_at": str(c.created_at),
            "updated_at": str(c.updated_at),
            "narrative_count": len(c.narratives) if c.narratives else 0,
        }
        for c in cases
    ]


@router.get("/{case_id}")
def get_case(
    case_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get full case details including customer, alerts, and narratives."""
    case = db.query(SARCase).filter(SARCase.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    # Log data access
    audit = AuditTrailManager(db)
    audit.log_action(
        user_id=current_user.id,
        action=AuditAction.DATA_ACCESSED,
        resource_type="case",
        resource_id=case.id,
        description=f"Case {case.case_number} accessed by {current_user.username}",
        domain="case",
    )
    db.commit()

    # Get customer info
    customer = None
    kyc = None
    if case.customer_id:
        cust = db.query(Customer).filter(Customer.id == case.customer_id).first()
        if cust:
            customer = {
                "id": cust.customer_id,
                "name": f"{cust.first_name} {cust.last_name}",
                "nationality": cust.nationality,
                "occupation": cust.occupation,
                "risk_rating": cust.risk_rating,
                "is_pep": cust.is_pep,
                "customer_since": str(cust.customer_since) if cust.customer_since else None,
            }
            kyc_record = db.query(CustomerKYC).filter(
                CustomerKYC.customer_id == cust.id
            ).first()
            if kyc_record:
                kyc = {
                    "source_of_funds": kyc_record.source_of_funds,
                    "expected_activity": kyc_record.expected_activity,
                    "kyc_status": kyc_record.kyc_status,
                    "adverse_media_hits": kyc_record.adverse_media_hits,
                    "sanctions_match": kyc_record.sanctions_match,
                }

    # Get linked alerts
    alert_links = db.query(SARCaseAlert).filter(SARCaseAlert.case_id == case.id).all()
    alert_ids = [al.alert_id for al in alert_links]
    alerts = db.query(TransactionAlert).filter(TransactionAlert.id.in_(alert_ids)).all() if alert_ids else []

    # Get narratives summary
    narratives = [
        {
            "id": n.id,
            "version": n.version,
            "status": n.status.value,
            "created_at": str(n.created_at),
        }
        for n in (case.narratives or [])
    ]

    return {
        "id": case.id,
        "case_number": case.case_number,
        "title": case.title,
        "status": case.status.value,
        "priority": case.priority.value if case.priority else "medium",
        "summary": case.summary,
        "customer": customer,
        "kyc": kyc,
        "hosting_environment": case.hosting_environment,
        "filing_deadline": str(case.filing_deadline) if case.filing_deadline else None,
        "created_at": str(case.created_at),
        "updated_at": str(case.updated_at),
        "alerts": [
            {
                "id": a.alert_id,
                "type": a.alert_type,
                "severity": a.severity.value if a.severity else None,
                "description": a.description,
                "details": a.details,
            }
            for a in alerts
        ],
        "narratives": narratives,
        "case_data_snapshot": case.case_data_snapshot,
    }


@router.get("/{case_id}/transactions")
def get_case_transactions(
    case_id: str,
    current_user: User = Depends(require_domain_access("transaction")),
    db: Session = Depends(get_db),
):
    """Get transactions linked to a case's customer."""
    case = db.query(SARCase).filter(SARCase.id == case_id).first()
    if not case or not case.customer_id:
        raise HTTPException(status_code=404, detail="Case or customer not found")

    accounts = db.query(Account).filter(Account.customer_id == case.customer_id).all()
    account_ids = [a.id for a in accounts]

    transactions = (
        db.query(Transaction)
        .filter(
            (Transaction.sender_account_id.in_(account_ids)) |
            (Transaction.receiver_account_id.in_(account_ids))
        )
        .order_by(Transaction.transaction_date)
        .all()
    )

    return [
        {
            "ref": t.transaction_ref,
            "amount": t.amount,
            "currency": t.currency,
            "type": t.transaction_type,
            "date": str(t.transaction_date),
            "description": t.description,
            "counterparty": t.counterparty_name,
            "counterparty_country": t.counterparty_country,
            "is_international": t.is_international,
            "risk_score": t.risk_score,
        }
        for t in transactions
    ]
