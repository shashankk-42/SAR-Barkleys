"""
Audit Trail Manager

Provides a structured, immutable audit trail for all SAR-related operations.
Two levels of auditing:
  1. AuditLog: System-wide action log (who did what, when)
  2. AuditTrailEntry: SAR-specific reasoning trail (why the AI wrote what it wrote)

Design Decisions:
  - Audit records are append-only; no updates or deletes
  - All entries include timestamps in UTC
  - Domain boundary is recorded for data isolation compliance
  - Reasoning traces capture the full chain from data → decision → language
"""
import uuid
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy.orm import Session
from loguru import logger

from database.models import AuditLog, AuditTrailEntry, AuditAction


class AuditTrailManager:
    """Manages both system audit logs and SAR-specific reasoning trails."""

    def __init__(self, db: Session):
        self.db = db

    # ──────────────────────────────────────────────────────────
    # System Audit Log
    # ──────────────────────────────────────────────────────────

    def log_action(
        self,
        action: AuditAction,
        user_id: Optional[str] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        description: Optional[str] = None,
        domain: Optional[str] = None,
        previous_state: Optional[dict] = None,
        new_state: Optional[dict] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> AuditLog:
        """
        Record a system-wide audit log entry.
        These are the regulatory-grade records of all actions.
        """
        log_entry = AuditLog(
            id=str(uuid.uuid4()),
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            description=description,
            domain=domain,
            previous_state=previous_state,
            new_state=new_state,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        self.db.add(log_entry)
        self.db.flush()

        logger.debug(
            f"Audit log: {action.value} | user={user_id} | "
            f"resource={resource_type}/{resource_id} | domain={domain}"
        )
        return log_entry

    # ──────────────────────────────────────────────────────────
    # SAR-Specific Audit Trail (Explainability)
    # ──────────────────────────────────────────────────────────

    def record_trail_entry(
        self,
        case_id: str,
        step_number: int,
        step_name: str,
        description: str,
        input_data: Optional[dict] = None,
        output_data: Optional[dict] = None,
        data_points_used: Optional[list] = None,
        rules_matched: Optional[list] = None,
        language_justification: Optional[str] = None,
        retrieved_context: Optional[dict] = None,
        confidence_score: Optional[float] = None,
        reasoning_trace: Optional[str] = None,
        narrative_id: Optional[str] = None,
    ) -> AuditTrailEntry:
        """
        Record a single step in the SAR narrative reasoning chain.

        This is the core of the explainability system. Each entry answers:
          - What data was used?
          - What rules/patterns were matched?
          - Why was specific language chosen?
          - How confident is the system?
        """
        entry = AuditTrailEntry(
            id=str(uuid.uuid4()),
            case_id=case_id,
            narrative_id=narrative_id,
            step_number=step_number,
            step_name=step_name,
            description=description,
            input_data=input_data,
            output_data=output_data,
            data_points_used=data_points_used,
            rules_matched=rules_matched,
            language_justification=language_justification,
            retrieved_context=retrieved_context,
            confidence_score=confidence_score,
            reasoning_trace=reasoning_trace,
        )
        self.db.add(entry)
        self.db.flush()

        logger.debug(
            f"Trail entry: step={step_number} ({step_name}) | "
            f"case={case_id} | confidence={confidence_score}"
        )
        return entry

    # ──────────────────────────────────────────────────────────
    # Query Methods
    # ──────────────────────────────────────────────────────────

    def get_case_trail(self, case_id: str) -> list[dict]:
        """Get the complete audit trail for a case, ordered by step."""
        entries = (
            self.db.query(AuditTrailEntry)
            .filter(AuditTrailEntry.case_id == case_id)
            .order_by(AuditTrailEntry.step_number)
            .all()
        )
        return [self._entry_to_dict(e) for e in entries]

    def get_case_audit_logs(self, case_id: str) -> list[dict]:
        """Get all audit logs related to a specific case."""
        logs = (
            self.db.query(AuditLog)
            .filter(AuditLog.resource_id == case_id)
            .order_by(AuditLog.created_at)
            .all()
        )
        return [self._log_to_dict(l) for l in logs]

    def get_user_audit_logs(self, user_id: str, limit: int = 50) -> list[dict]:
        """Get recent audit logs for a specific user."""
        logs = (
            self.db.query(AuditLog)
            .filter(AuditLog.user_id == user_id)
            .order_by(AuditLog.created_at.desc())
            .limit(limit)
            .all()
        )
        return [self._log_to_dict(l) for l in logs]

    def get_domain_access_log(self, domain: str, limit: int = 100) -> list[dict]:
        """Get audit logs for a specific domain - for data leakage monitoring."""
        logs = (
            self.db.query(AuditLog)
            .filter(AuditLog.domain == domain)
            .order_by(AuditLog.created_at.desc())
            .limit(limit)
            .all()
        )
        return [self._log_to_dict(l) for l in logs]

    def get_narrative_reasoning(self, narrative_id: str) -> list[dict]:
        """Get the reasoning trail for a specific narrative version."""
        entries = (
            self.db.query(AuditTrailEntry)
            .filter(AuditTrailEntry.narrative_id == narrative_id)
            .order_by(AuditTrailEntry.step_number)
            .all()
        )
        return [self._entry_to_dict(e) for e in entries]

    # ──────────────────────────────────────────────────────────
    # Serialization
    # ──────────────────────────────────────────────────────────

    @staticmethod
    def _entry_to_dict(entry: AuditTrailEntry) -> dict:
        return {
            "id": entry.id,
            "case_id": entry.case_id,
            "narrative_id": entry.narrative_id,
            "step_number": entry.step_number,
            "step_name": entry.step_name,
            "description": entry.description,
            "input_data": entry.input_data,
            "output_data": entry.output_data,
            "data_points_used": entry.data_points_used,
            "rules_matched": entry.rules_matched,
            "language_justification": entry.language_justification,
            "retrieved_context": entry.retrieved_context,
            "confidence_score": entry.confidence_score,
            "reasoning_trace": entry.reasoning_trace,
            "created_at": str(entry.created_at) if entry.created_at else None,
        }

    @staticmethod
    def _log_to_dict(log: AuditLog) -> dict:
        return {
            "id": log.id,
            "user_id": log.user_id,
            "action": log.action.value if log.action else None,
            "resource_type": log.resource_type,
            "resource_id": log.resource_id,
            "description": log.description,
            "domain": log.domain,
            "previous_state": log.previous_state,
            "new_state": log.new_state,
            "ip_address": log.ip_address,
            "created_at": str(log.created_at) if log.created_at else None,
        }
