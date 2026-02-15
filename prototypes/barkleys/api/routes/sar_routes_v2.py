"""
SAR Generation Routes - v2 (Multi-Agent Pipeline)

Provides endpoints for the multi-agent SAR generation system.
v1 routes remain untouched at /api/sar/* for backward compatibility.

Endpoints:
  POST   /api/v2/sar/generate           - Multi-agent narrative generation
  POST   /api/v2/sar/edit-and-grade     - Submit edits + trigger G2 grading
  GET    /api/v2/sar/conversation/{id}  - Get conversation details
  GET    /api/v2/sar/suggestions/{nid}  - Get inline suggestions for a narrative
  POST   /api/v2/sar/assign             - Profile-based case assignment
  GET    /api/v2/sar/credits/{uid}      - Get analyst credit balance
  GET    /api/v2/sar/leaderboard        - Analyst leaderboard
  POST   /api/v2/sar/analyst-profile    - Create/update analyst profile
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime, timezone

from database.connection import get_db
from database.models import (
    User, SARCase, SARNarrative, AgentConversation, InlineSuggestion,
    AnalystProfile, NarrativeStatus, CaseStatus, AuditAction,
)
from auth.jwt_handler import get_current_user
from auth.rbac import require_permission, require_domain_access
from sar_engine.multi_agent_orchestrator import MultiAgentOrchestrator
from sar_engine.profile_assignment import ProfileAssignmentEngine
from sar_engine.credit_system import CreditSystem
from audit.trail import AuditTrailManager

router = APIRouter(prefix="/api/v2/sar", tags=["SAR v2 - Multi-Agent"])


# ── Request / Response Models ──

class GenerateV2Request(BaseModel):
    case_id: str
    investigator_model: Optional[str] = None
    narrator_model: Optional[str] = None
    grader_model: Optional[str] = None
    overseer_model: Optional[str] = None


class EditAndGradeRequest(BaseModel):
    conversation_id: str
    edited_narrative: str
    edit_summary: str = ""
    analyst_turnaround_minutes: Optional[float] = None


class AssignCaseRequest(BaseModel):
    case_id: str
    mode: str = Field(default="auto", pattern="^(auto|manual|pool)$")
    manual_analyst_id: Optional[str] = None


class AnalystProfileRequest(BaseModel):
    specializations: list[str] = []
    max_active_cases: int = 10


# ── Endpoints ──

@router.post("/generate")
def generate_narrative_v2(
    request: GenerateV2Request,
    current_user: User = Depends(require_permission("can_generate_narrative")),
    domain_user: User = Depends(require_domain_access("case")),
    db: Session = Depends(get_db),
):
    """
    Generate a SAR narrative using the multi-agent pipeline.

    Pipeline: Investigator (A1) → Narrator (A2) → Grader (G1) → Overseer
    Returns full pipeline results including narrative, grades, suggestions.
    """
    case = db.query(SARCase).filter(SARCase.id == request.case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    orchestrator = MultiAgentOrchestrator(db)

    try:
        result = orchestrator.generate(
            case_id=request.case_id,
            user_id=current_user.id,
            investigator_model=request.investigator_model,
            narrator_model=request.narrator_model,
            grader_model=request.grader_model,
            overseer_model=request.overseer_model,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Multi-agent generation failed: {str(e)}"
        )

    # Award G1 generation credits
    try:
        credit_system = CreditSystem(db)
        credit_system.award_generation_credits(result["conversation_id"])
    except Exception:
        pass  # Non-critical

    return {
        "status": "success",
        "generation_mode": "v2_multi_agent",
        **result,
    }


@router.post("/edit-and-grade")
def edit_and_grade_g2(
    request: EditAndGradeRequest,
    current_user: User = Depends(require_permission("can_edit_narrative")),
    db: Session = Depends(get_db),
):
    """
    Submit analyst edits and trigger G2 grading.

    Computes edit distance, runs G2 assessment, and updates credits.
    """
    orchestrator = MultiAgentOrchestrator(db)

    try:
        result = orchestrator.process_edit_and_grade_g2(
            conversation_id=request.conversation_id,
            edited_narrative=request.edited_narrative,
            user_id=current_user.id,
            edit_summary=request.edit_summary,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Edit and grade failed: {str(e)}"
        )

    # Award edit credits
    try:
        credit_system = CreditSystem(db)
        credit_system.award_edit_credits(
            request.conversation_id,
            analyst_turnaround_minutes=request.analyst_turnaround_minutes,
        )
    except Exception:
        pass  # Non-critical

    return {
        "status": "success",
        **result,
    }


@router.get("/conversation/{conversation_id}")
def get_conversation(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get full conversation details including agent messages and grades."""
    conversation = db.query(AgentConversation).filter(
        AgentConversation.id == conversation_id
    ).first()

    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")

    return {
        "id": conversation.id,
        "case_id": conversation.case_id,
        "status": conversation.status.value if conversation.status else None,
        "initiated_by": conversation.initiated_by,
        "created_at": conversation.created_at.isoformat() if conversation.created_at else None,
        "completed_at": conversation.completed_at.isoformat() if conversation.completed_at else None,
        "narrative_id": conversation.narrative_id,
        "models": {
            "investigator": conversation.investigator_model,
            "narrator": conversation.narrator_model,
            "grader": conversation.grader_model,
            "overseer": conversation.overseer_model,
        },
        "timing": {
            "investigation": conversation.investigation_time_seconds,
            "narration": conversation.narration_time_seconds,
            "total": conversation.total_time_seconds,
        },
        "grades": {
            "g1_score": conversation.g1_score,
            "g1_report": conversation.g1_report,
            "g2_score": conversation.g2_score,
            "g2_report": conversation.g2_report,
        },
        "overseer_report": conversation.overseer_report,
        "investigation_report": conversation.investigation_report,
        "edit_distance_ratio": conversation.edit_distance_ratio,
    }


@router.get("/suggestions/{narrative_id}")
def get_inline_suggestions(
    narrative_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get all inline suggestions for a narrative."""
    suggestions = db.query(InlineSuggestion).filter(
        InlineSuggestion.narrative_id == narrative_id,
        InlineSuggestion.is_active == True,
    ).all()

    return {
        "narrative_id": narrative_id,
        "count": len(suggestions),
        "suggestions": [
            {
                "id": s.id,
                "section_name": s.section_name,
                "target_text": s.target_text,
                "suggested_text": s.suggested_text,
                "suggestion_type": s.suggestion_type,
                "reasoning": s.reasoning,
                "citations": s.citations,
                "accepted": s.accepted,
            }
            for s in suggestions
        ],
    }


@router.post("/suggestions/{suggestion_id}/accept")
def accept_suggestion(
    suggestion_id: str,
    current_user: User = Depends(require_permission("can_edit_narrative")),
    db: Session = Depends(get_db),
):
    """Accept an inline suggestion."""
    suggestion = db.query(InlineSuggestion).filter(
        InlineSuggestion.id == suggestion_id,
    ).first()

    if not suggestion:
        raise HTTPException(status_code=404, detail="Suggestion not found")

    suggestion.accepted = True
    suggestion.accepted_by = current_user.id
    suggestion.accepted_at = datetime.now(timezone.utc)
    db.commit()

    return {"status": "accepted", "suggestion_id": suggestion_id}


@router.post("/suggestions/{suggestion_id}/reject")
def reject_suggestion(
    suggestion_id: str,
    current_user: User = Depends(require_permission("can_edit_narrative")),
    db: Session = Depends(get_db),
):
    """Reject an inline suggestion."""
    suggestion = db.query(InlineSuggestion).filter(
        InlineSuggestion.id == suggestion_id,
    ).first()

    if not suggestion:
        raise HTTPException(status_code=404, detail="Suggestion not found")

    suggestion.accepted = False
    db.commit()

    return {"status": "rejected", "suggestion_id": suggestion_id}


# ── Assignment Endpoints ──

@router.post("/assign")
def assign_case(
    request: AssignCaseRequest,
    current_user: User = Depends(require_permission("can_assign_cases")),
    db: Session = Depends(get_db),
):
    """
    Assign a case to an analyst using profile-based matching.

    Modes:
      - auto: System picks best-fit analyst
      - manual: Supervisor assigns directly (requires manual_analyst_id)
      - pool: Returns eligible analysts for claim-based pickup
    """
    engine = ProfileAssignmentEngine(db)

    try:
        result = engine.assign_case(
            case_id=request.case_id,
            mode=request.mode,
            manual_analyst_id=request.manual_analyst_id,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return {"status": "success", **result}


# ── Credit & Profile Endpoints ──

@router.get("/credits/{analyst_id}")
def get_credits(
    analyst_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get credit balance and recent transactions for an analyst."""
    credit_system = CreditSystem(db)
    return credit_system.get_analyst_balance(analyst_id)


@router.get("/leaderboard")
def get_leaderboard(
    limit: int = 20,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get analyst leaderboard ranked by credit balance."""
    credit_system = CreditSystem(db)
    return {
        "leaderboard": credit_system.get_leaderboard(limit=limit),
    }


@router.post("/analyst-profile")
def create_or_update_profile(
    request: AnalystProfileRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create or update the current user's analyst profile."""
    profile = db.query(AnalystProfile).filter(
        AnalystProfile.user_id == current_user.id,
    ).first()

    if profile:
        profile.specializations = request.specializations
        profile.max_active_cases = request.max_active_cases
        profile.updated_at = datetime.now(timezone.utc)
    else:
        profile = AnalystProfile(
            id=str(__import__("uuid").uuid4()),
            user_id=current_user.id,
            specializations=request.specializations,
            max_active_cases=request.max_active_cases,
        )
        db.add(profile)

    db.commit()

    return {
        "status": "success",
        "profile": {
            "user_id": current_user.id,
            "specializations": profile.specializations,
            "max_active_cases": profile.max_active_cases,
            "credit_balance": profile.credit_balance or 0,
            "active_case_count": profile.active_case_count or 0,
        },
    }


@router.get("/analyst-profile/{analyst_id}")
def get_analyst_profile(
    analyst_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get an analyst's profile."""
    profile = db.query(AnalystProfile).filter(
        AnalystProfile.user_id == analyst_id,
    ).first()

    if not profile:
        raise HTTPException(status_code=404, detail="Analyst profile not found")

    return {
        "user_id": profile.user_id,
        "specializations": profile.specializations or [],
        "max_active_cases": profile.max_active_cases,
        "active_case_count": profile.active_case_count or 0,
        "credit_balance": profile.credit_balance or 0,
        "avg_g2_score": profile.avg_g2_score,
        "total_cases_completed": profile.total_cases_completed or 0,
        "is_active": profile.is_active,
    }
