"""
Alert Engine

Generates system-level alerts for compliance officers based on:
  1. Filing deadline proximity
  2. High-risk case creation
  3. Low model confidence
  4. Narrative approval requirements
  5. Unusual data access patterns

Design Decision: Alerts are persisted in the database, not ephemeral.
This ensures auditability and allows for alert dashboards.
"""
import uuid
from datetime import datetime, timezone, timedelta
from typing import Optional
from sqlalchemy.orm import Session
from loguru import logger

from database.models import (
    SystemAlert, SARCase, SARNarrative, AlertSeverity,
    CaseStatus, NarrativeStatus, UserRole
)


class AlertEngine:
    """Generates and manages system alerts."""

    def __init__(self, db: Session):
        self.db = db

    def check_filing_deadlines(self, days_threshold: int = 7) -> list[SystemAlert]:
        """Generate alerts for cases approaching filing deadlines."""
        cutoff = datetime.now(timezone.utc) + timedelta(days=days_threshold)
        alerts_created = []

        cases = (
            self.db.query(SARCase)
            .filter(
                SARCase.filing_deadline <= cutoff,
                SARCase.status.notin_([CaseStatus.FILED, CaseStatus.CLOSED]),
            )
            .all()
        )

        for case in cases:
            days_remaining = (case.filing_deadline - datetime.now(timezone.utc)).days
            severity = AlertSeverity.CRITICAL if days_remaining <= 2 else AlertSeverity.HIGH

            # Check if alert already exists
            existing = self.db.query(SystemAlert).filter(
                SystemAlert.alert_type == "deadline_approaching",
                SystemAlert.related_case_id == case.id,
                SystemAlert.is_dismissed == False,
            ).first()

            if not existing:
                alert = SystemAlert(
                    id=str(uuid.uuid4()),
                    alert_type="deadline_approaching",
                    severity=severity,
                    title=f"Filing Deadline - {case.case_number}",
                    message=f"Case {case.case_number} ({case.title[:80]}...) filing deadline is "
                            f"{case.filing_deadline.strftime('%Y-%m-%d')}. {days_remaining} days remaining.",
                    related_case_id=case.id,
                    target_role=UserRole.COMPLIANCE_OFFICER,
                )
                self.db.add(alert)
                alerts_created.append(alert)
                logger.info(f"Alert created: deadline for {case.case_number} in {days_remaining} days")

        if alerts_created:
            self.db.flush()

        return alerts_created

    def alert_high_risk_case(self, case: SARCase) -> Optional[SystemAlert]:
        """Generate alert for newly created high-risk/critical cases."""
        if case.priority not in [AlertSeverity.HIGH, AlertSeverity.CRITICAL]:
            return None

        alert = SystemAlert(
            id=str(uuid.uuid4()),
            alert_type="high_risk_case",
            severity=case.priority,
            title=f"High-Risk Case: {case.case_number}",
            message=f"New {case.priority.value.upper()} priority case created: {case.title}",
            related_case_id=case.id,
            target_role=UserRole.SENIOR_ANALYST,
        )
        self.db.add(alert)
        self.db.flush()
        return alert

    def alert_low_confidence(
        self, case: SARCase, confidence_score: float, section: str
    ) -> Optional[SystemAlert]:
        """Alert when model confidence is below threshold."""
        if confidence_score >= 0.7:
            return None

        alert = SystemAlert(
            id=str(uuid.uuid4()),
            alert_type="model_confidence_low",
            severity=AlertSeverity.MEDIUM,
            title=f"Low AI Confidence - {case.case_number}",
            message=f"The AI model reported low confidence ({confidence_score:.0%}) "
                    f"for section '{section}' in case {case.case_number}. "
                    f"Manual review is strongly recommended.",
            related_case_id=case.id,
            target_role=UserRole.SENIOR_ANALYST,
        )
        self.db.add(alert)
        self.db.flush()
        return alert

    def alert_narrative_ready_for_review(
        self, case: SARCase, narrative: SARNarrative
    ) -> Optional[SystemAlert]:
        """Alert when a narrative is ready for senior review/approval."""
        alert = SystemAlert(
            id=str(uuid.uuid4()),
            alert_type="narrative_review_required",
            severity=AlertSeverity.MEDIUM,
            title=f"Narrative Review Required - {case.case_number}",
            message=f"SAR narrative v{narrative.version} for case {case.case_number} "
                    f"is ready for review and approval.",
            related_case_id=case.id,
            target_role=UserRole.COMPLIANCE_OFFICER,
        )
        self.db.add(alert)
        self.db.flush()
        return alert

    def get_user_alerts(
        self, user_id: Optional[str] = None, role: Optional[UserRole] = None,
        include_dismissed: bool = False
    ) -> list[dict]:
        """Get alerts for a user based on their ID or role."""
        query = self.db.query(SystemAlert)

        if not include_dismissed:
            query = query.filter(SystemAlert.is_dismissed == False)

        if user_id:
            query = query.filter(
                (SystemAlert.target_user_id == user_id) |
                (SystemAlert.target_user_id == None)
            )

        if role:
            query = query.filter(
                (SystemAlert.target_role == role) |
                (SystemAlert.target_role == None)
            )

        alerts = query.order_by(SystemAlert.created_at.desc()).all()

        return [
            {
                "id": a.id,
                "type": a.alert_type,
                "severity": a.severity.value if a.severity else "medium",
                "title": a.title,
                "message": a.message,
                "related_case_id": a.related_case_id,
                "is_read": a.is_read,
                "created_at": str(a.created_at),
            }
            for a in alerts
        ]

    def mark_read(self, alert_id: str):
        """Mark an alert as read."""
        alert = self.db.query(SystemAlert).filter(SystemAlert.id == alert_id).first()
        if alert:
            alert.is_read = True
            self.db.flush()

    def dismiss_alert(self, alert_id: str):
        """Dismiss an alert."""
        alert = self.db.query(SystemAlert).filter(SystemAlert.id == alert_id).first()
        if alert:
            alert.is_dismissed = True
            self.db.flush()
