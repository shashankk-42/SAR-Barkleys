"""
SAR Generation Routes
Core API for generating, editing, approving, and managing SAR narratives.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timezone

from database.connection import get_db
from database.models import (
    User, SARCase, SARNarrative, NarrativeStatus, CaseStatus, AuditAction
)
from auth.jwt_handler import get_current_user
from auth.rbac import require_permission, require_domain_access
from sar_engine.generator import SARNarrativeGenerator
from rag.vector_store import get_vector_store
from audit.trail import AuditTrailManager
from alerts.alert_engine import AlertEngine

router = APIRouter(prefix="/api/sar", tags=["SAR Narratives"])


class GenerateRequest(BaseModel):
    case_id: str
    hosting_environment: Optional[str] = "on-premises"


class EditNarrativeRequest(BaseModel):
    narrative_id: str
    updated_text: str
    edit_summary: str


class ApproveRequest(BaseModel):
    narrative_id: str
    approval_notes: Optional[str] = ""


class RejectRequest(BaseModel):
    narrative_id: str
    rejection_reason: str


@router.post("/generate")
def generate_narrative(
    request: GenerateRequest,
    current_user: User = Depends(require_permission("can_generate_narrative")),
    domain_user: User = Depends(require_domain_access("case")),
    db: Session = Depends(get_db),
):
    """
    Generate a SAR narrative for a case.
    Triggers the full pipeline: data collection → analysis → generation → audit trail.
    """
    # Validate case exists
    case = db.query(SARCase).filter(SARCase.id == request.case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    # Update hosting environment if specified
    if request.hosting_environment:
        case.hosting_environment = request.hosting_environment

    # Retrieve RAG context
    vector_store = get_vector_store()
    rag_context = vector_store.retrieve_regulatory_context(
        query=case.title or case.summary or "SAR narrative regulatory guidelines"
    )
    similar_sars = vector_store.retrieve_similar_sars(
        query=case.title or case.summary or "money laundering suspicious activity"
    )

    # Generate narrative
    generator = SARNarrativeGenerator(db)
    result = generator.generate_narrative(
        case_id=request.case_id,
        user_id=current_user.id,
        rag_context=rag_context,
        similar_sars=similar_sars,
    )

    # Create alert for review
    alert_engine = AlertEngine(db)
    narrative = db.query(SARNarrative).filter(SARNarrative.id == result["narrative_id"]).first()
    if narrative:
        alert_engine.alert_narrative_ready_for_review(case, narrative)
    db.commit()

    return result


@router.put("/edit")
def edit_narrative(
    request: EditNarrativeRequest,
    current_user: User = Depends(require_permission("can_edit_narrative")),
    db: Session = Depends(get_db),
):
    """
    Human analyst edits a narrative draft.
    Tracks the diff and logs the edit in the audit trail.
    """
    narrative = db.query(SARNarrative).filter(
        SARNarrative.id == request.narrative_id
    ).first()
    if not narrative:
        raise HTTPException(status_code=404, detail="Narrative not found")

    if narrative.status in [NarrativeStatus.APPROVED, NarrativeStatus.FILED]:
        raise HTTPException(
            status_code=400,
            detail="Cannot edit an approved or filed narrative"
        )

    # Track changes
    previous_text = narrative.narrative_text
    narrative.narrative_text = request.updated_text
    narrative.edited_by_id = current_user.id
    narrative.edited_at = datetime.now(timezone.utc)
    narrative.edit_summary = request.edit_summary
    narrative.status = NarrativeStatus.UNDER_REVIEW
    narrative.human_edits = {
        "edited_by": current_user.full_name,
        "edit_summary": request.edit_summary,
        "previous_length": len(previous_text),
        "new_length": len(request.updated_text),
    }

    # Audit log
    audit = AuditTrailManager(db)
    audit.log_action(
        user_id=current_user.id,
        action=AuditAction.NARRATIVE_EDITED,
        resource_type="narrative",
        resource_id=narrative.id,
        description=f"Narrative edited by {current_user.full_name}: {request.edit_summary}",
        domain="case",
        previous_state={"text_length": len(previous_text)},
        new_state={"text_length": len(request.updated_text)},
    )

    db.commit()

    return {
        "narrative_id": narrative.id,
        "status": narrative.status.value,
        "edited_by": current_user.full_name,
        "edited_at": str(narrative.edited_at),
        "message": "Narrative updated successfully"
    }


@router.post("/approve")
def approve_narrative(
    request: ApproveRequest,
    current_user: User = Depends(require_permission("can_approve_narrative")),
    db: Session = Depends(get_db),
):
    """
    Compliance officer approves a narrative for filing.
    Only senior analysts and compliance officers can approve.
    """
    narrative = db.query(SARNarrative).filter(
        SARNarrative.id == request.narrative_id
    ).first()
    if not narrative:
        raise HTTPException(status_code=404, detail="Narrative not found")

    if narrative.status == NarrativeStatus.FILED:
        raise HTTPException(status_code=400, detail="Narrative already filed")

    narrative.status = NarrativeStatus.APPROVED
    narrative.approved_by_id = current_user.id
    narrative.approved_at = datetime.now(timezone.utc)
    narrative.approval_notes = request.approval_notes

    # Update case status
    case = db.query(SARCase).filter(SARCase.id == narrative.case_id).first()
    if case:
        case.status = CaseStatus.APPROVED
        case.updated_at = datetime.now(timezone.utc)

    # Audit log
    audit = AuditTrailManager(db)
    audit.log_action(
        user_id=current_user.id,
        action=AuditAction.NARRATIVE_APPROVED,
        resource_type="narrative",
        resource_id=narrative.id,
        description=f"Narrative approved by {current_user.full_name}",
        domain="case",
    )

    db.commit()

    return {
        "narrative_id": narrative.id,
        "status": "approved",
        "approved_by": current_user.full_name,
        "approved_at": str(narrative.approved_at),
    }


@router.post("/reject")
def reject_narrative(
    request: RejectRequest,
    current_user: User = Depends(require_permission("can_approve_narrative")),
    db: Session = Depends(get_db),
):
    """Reject a narrative and send back for revision."""
    narrative = db.query(SARNarrative).filter(
        SARNarrative.id == request.narrative_id
    ).first()
    if not narrative:
        raise HTTPException(status_code=404, detail="Narrative not found")

    narrative.status = NarrativeStatus.REVISION_REQUESTED
    narrative.approval_notes = f"REJECTED: {request.rejection_reason}"

    # Update case status
    case = db.query(SARCase).filter(SARCase.id == narrative.case_id).first()
    if case:
        case.status = CaseStatus.ANALYST_REVIEW
        case.updated_at = datetime.now(timezone.utc)

    audit = AuditTrailManager(db)
    audit.log_action(
        user_id=current_user.id,
        action=AuditAction.NARRATIVE_REJECTED,
        resource_type="narrative",
        resource_id=narrative.id,
        description=f"Narrative rejected by {current_user.full_name}: {request.rejection_reason}",
        domain="case",
    )

    db.commit()

    return {
        "narrative_id": narrative.id,
        "status": "revision_requested",
        "rejection_reason": request.rejection_reason,
    }


@router.get("/narrative/{narrative_id}")
def get_narrative(
    narrative_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get a specific narrative by ID."""
    narrative = db.query(SARNarrative).filter(
        SARNarrative.id == narrative_id
    ).first()
    if not narrative:
        raise HTTPException(status_code=404, detail="Narrative not found")

    return {
        "id": narrative.id,
        "case_id": narrative.case_id,
        "version": narrative.version,
        "status": narrative.status.value,
        "narrative_text": narrative.narrative_text,
        "sections": narrative.sections,
        "model_used": narrative.model_used,
        "generation_time_seconds": narrative.generation_time_seconds,
        "edited_by_id": narrative.edited_by_id,
        "edited_at": str(narrative.edited_at) if narrative.edited_at else None,
        "edit_summary": narrative.edit_summary,
        "approved_by_id": narrative.approved_by_id,
        "approved_at": str(narrative.approved_at) if narrative.approved_at else None,
        "approval_notes": narrative.approval_notes,
        "created_at": str(narrative.created_at),
    }


@router.get("/case/{case_id}/narratives")
def get_case_narratives(
    case_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get all narrative versions for a case."""
    narratives = (
        db.query(SARNarrative)
        .filter(SARNarrative.case_id == case_id)
        .order_by(SARNarrative.version.desc())
        .all()
    )

    return [
        {
            "id": n.id,
            "version": n.version,
            "status": n.status.value,
            "model_used": n.model_used,
            "generation_time_seconds": n.generation_time_seconds,
            "created_at": str(n.created_at),
            "edited_at": str(n.edited_at) if n.edited_at else None,
            "approved_at": str(n.approved_at) if n.approved_at else None,
        }
        for n in narratives
    ]
