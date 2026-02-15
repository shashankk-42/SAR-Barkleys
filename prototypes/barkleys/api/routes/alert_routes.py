"""
Alert Routes
System alert management endpoints.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import Optional

from database.connection import get_db
from database.models import User
from auth.jwt_handler import get_current_user
from alerts.alert_engine import AlertEngine

router = APIRouter(prefix="/api/alerts", tags=["Alerts"])


@router.get("/")
def get_alerts(
    include_dismissed: bool = False,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get alerts for the current user based on their role."""
    engine = AlertEngine(db)
    alerts = engine.get_user_alerts(
        user_id=current_user.id,
        role=current_user.role,
        include_dismissed=include_dismissed,
    )
    return {"total": len(alerts), "alerts": alerts}


@router.post("/{alert_id}/read")
def mark_alert_read(
    alert_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Mark an alert as read."""
    engine = AlertEngine(db)
    engine.mark_read(alert_id)
    db.commit()
    return {"status": "read", "alert_id": alert_id}


@router.post("/{alert_id}/dismiss")
def dismiss_alert(
    alert_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Dismiss an alert."""
    engine = AlertEngine(db)
    engine.dismiss_alert(alert_id)
    db.commit()
    return {"status": "dismissed", "alert_id": alert_id}


@router.post("/check-deadlines")
def check_deadlines(
    days: int = 7,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Manually trigger deadline check (also runs on schedule)."""
    engine = AlertEngine(db)
    new_alerts = engine.check_filing_deadlines(days_threshold=days)
    db.commit()
    return {
        "new_alerts_created": len(new_alerts),
        "message": f"Checked for filing deadlines within {days} days"
    }
