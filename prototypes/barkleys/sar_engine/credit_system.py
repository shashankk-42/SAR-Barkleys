"""
Credit System

Awards and deducts credits to analysts based on SAR quality metrics:

  ┌───────────────────────────────────────────────┐
  │ CREDIT CALCULATION                            │
  │                                               │
  │  + G1 Score bonus   (auto-generated quality)  │
  │  + G2 Score bonus   (post-edit quality)       │
  │  + Edit improvement (G2 > G1 delta)           │
  │  + Speed bonus      (fast turnaround)         │
  │  - Heavy edit       (lots of changes needed)  │
  │  - Rework penalty   (multiple revisions)      │
  │  - Late penalty     (past SLA deadline)       │
  │                                               │
  │  Credits influence:                           │
  │   → Case assignment priority                  │
  │   → Analyst leaderboard ranking               │
  │   → Performance reviews                       │
  └───────────────────────────────────────────────┘
"""
import uuid
from datetime import datetime, timezone
from typing import Optional
from loguru import logger
from sqlalchemy.orm import Session

from database.models import (
    CreditTransaction, CreditActionType,
    AnalystProfile, AgentConversation,
)


# ── Credit Rules ──
CREDIT_RULES = {
    # G1 score brackets
    "g1_excellent": {"min_score": 8.5, "credits": 15, "label": "Excellent auto-generated quality"},
    "g1_good": {"min_score": 7.0, "credits": 10, "label": "Good auto-generated quality"},
    "g1_acceptable": {"min_score": 5.5, "credits": 5, "label": "Acceptable auto-generated quality"},
    "g1_poor": {"min_score": 0, "credits": 0, "label": "Poor auto-generated quality"},

    # G2 score brackets
    "g2_excellent": {"min_score": 9.0, "credits": 20, "label": "Excellent post-edit quality"},
    "g2_good": {"min_score": 7.5, "credits": 12, "label": "Good post-edit quality"},
    "g2_acceptable": {"min_score": 6.0, "credits": 5, "label": "Acceptable post-edit quality"},
    "g2_poor": {"min_score": 0, "credits": 0, "label": "Poor post-edit quality"},

    # Edit improvement bonus: G2 - G1
    "improvement_large": {"min_delta": 2.0, "credits": 10, "label": "Major quality improvement through editing"},
    "improvement_small": {"min_delta": 0.5, "credits": 5, "label": "Quality improvement through editing"},

    # Speed bonuses (total analyst turnaround minutes)
    "speed_fast": {"max_minutes": 15, "credits": 8, "label": "Fast turnaround (<15 min)"},
    "speed_normal": {"max_minutes": 30, "credits": 3, "label": "Normal turnaround (<30 min)"},

    # Penalties
    "heavy_edit_penalty": {"edit_distance_threshold": 0.5, "credits": -5, "label": "Heavy edits required (>50% changes)"},
    "rework_penalty": {"credits": -8, "label": "Required rework / re-generation"},
    "late_penalty_per_hour": {"credits": -2, "label": "Late submission penalty (per hour)"},
}


class CreditSystem:
    """Manages analyst credits based on SAR quality and performance."""

    def __init__(self, db: Session):
        self.db = db

    def award_generation_credits(self, conversation_id: str) -> list[dict]:
        """
        Award credits after G1 generation.
        Called automatically by orchestrator after pipeline completes.
        """
        conversation = self.db.query(AgentConversation).filter(
            AgentConversation.id == conversation_id
        ).first()
        if not conversation:
            return []

        analyst_id = conversation.initiated_by
        g1_score = conversation.g1_score or 0
        transactions = []

        # G1 score credits
        if g1_score >= 8.5:
            txn = self._create_transaction(
                analyst_id, conversation_id,
                CreditActionType.G1_QUALITY_BONUS,
                CREDIT_RULES["g1_excellent"]["credits"],
                CREDIT_RULES["g1_excellent"]["label"],
                {"g1_score": g1_score},
            )
            transactions.append(txn)
        elif g1_score >= 7.0:
            txn = self._create_transaction(
                analyst_id, conversation_id,
                CreditActionType.G1_QUALITY_BONUS,
                CREDIT_RULES["g1_good"]["credits"],
                CREDIT_RULES["g1_good"]["label"],
                {"g1_score": g1_score},
            )
            transactions.append(txn)
        elif g1_score >= 5.5:
            txn = self._create_transaction(
                analyst_id, conversation_id,
                CreditActionType.G1_QUALITY_BONUS,
                CREDIT_RULES["g1_acceptable"]["credits"],
                CREDIT_RULES["g1_acceptable"]["label"],
                {"g1_score": g1_score},
            )
            transactions.append(txn)

        self.db.commit()
        return transactions

    def award_edit_credits(self, conversation_id: str, analyst_turnaround_minutes: Optional[float] = None) -> list[dict]:
        """
        Award/deduct credits after G2 grading.
        Called after analyst submits edits and G2 completes.
        """
        conversation = self.db.query(AgentConversation).filter(
            AgentConversation.id == conversation_id
        ).first()
        if not conversation:
            return []

        analyst_id = conversation.initiated_by
        g2_score = conversation.g2_score or 0
        g1_score = conversation.g1_score or 0
        edit_distance = conversation.edit_distance_ratio or 0
        transactions = []

        # ── G2 Score Credits ──
        if g2_score >= 9.0:
            transactions.append(self._create_transaction(
                analyst_id, conversation_id,
                CreditActionType.G2_QUALITY_BONUS,
                CREDIT_RULES["g2_excellent"]["credits"],
                CREDIT_RULES["g2_excellent"]["label"],
                {"g2_score": g2_score},
            ))
        elif g2_score >= 7.5:
            transactions.append(self._create_transaction(
                analyst_id, conversation_id,
                CreditActionType.G2_QUALITY_BONUS,
                CREDIT_RULES["g2_good"]["credits"],
                CREDIT_RULES["g2_good"]["label"],
                {"g2_score": g2_score},
            ))
        elif g2_score >= 6.0:
            transactions.append(self._create_transaction(
                analyst_id, conversation_id,
                CreditActionType.G2_QUALITY_BONUS,
                CREDIT_RULES["g2_acceptable"]["credits"],
                CREDIT_RULES["g2_acceptable"]["label"],
                {"g2_score": g2_score},
            ))

        # ── Edit Improvement Bonus ──
        delta = g2_score - g1_score
        if delta >= 2.0:
            transactions.append(self._create_transaction(
                analyst_id, conversation_id,
                CreditActionType.EDIT_IMPROVEMENT_BONUS,
                CREDIT_RULES["improvement_large"]["credits"],
                CREDIT_RULES["improvement_large"]["label"],
                {"g1": g1_score, "g2": g2_score, "delta": delta},
            ))
        elif delta >= 0.5:
            transactions.append(self._create_transaction(
                analyst_id, conversation_id,
                CreditActionType.EDIT_IMPROVEMENT_BONUS,
                CREDIT_RULES["improvement_small"]["credits"],
                CREDIT_RULES["improvement_small"]["label"],
                {"g1": g1_score, "g2": g2_score, "delta": delta},
            ))

        # ── Speed Bonus ──
        if analyst_turnaround_minutes is not None:
            if analyst_turnaround_minutes <= 15:
                transactions.append(self._create_transaction(
                    analyst_id, conversation_id,
                    CreditActionType.SPEED_BONUS,
                    CREDIT_RULES["speed_fast"]["credits"],
                    CREDIT_RULES["speed_fast"]["label"],
                    {"turnaround_minutes": analyst_turnaround_minutes},
                ))
            elif analyst_turnaround_minutes <= 30:
                transactions.append(self._create_transaction(
                    analyst_id, conversation_id,
                    CreditActionType.SPEED_BONUS,
                    CREDIT_RULES["speed_normal"]["credits"],
                    CREDIT_RULES["speed_normal"]["label"],
                    {"turnaround_minutes": analyst_turnaround_minutes},
                ))

        # ── Heavy Edit Penalty ──
        if edit_distance > CREDIT_RULES["heavy_edit_penalty"]["edit_distance_threshold"]:
            transactions.append(self._create_transaction(
                analyst_id, conversation_id,
                CreditActionType.HEAVY_EDIT_PENALTY,
                CREDIT_RULES["heavy_edit_penalty"]["credits"],
                CREDIT_RULES["heavy_edit_penalty"]["label"],
                {"edit_distance": edit_distance},
            ))

        self.db.commit()
        return transactions

    def apply_rework_penalty(self, analyst_id: str, conversation_id: str) -> dict:
        """Apply penalty when a narrative needs to be re-generated."""
        txn = self._create_transaction(
            analyst_id, conversation_id,
            CreditActionType.REWORK_PENALTY,
            CREDIT_RULES["rework_penalty"]["credits"],
            CREDIT_RULES["rework_penalty"]["label"],
        )
        self.db.commit()
        return txn

    def get_analyst_balance(self, analyst_id: str) -> dict:
        """Get current credit balance and history summary for an analyst."""
        profile = self.db.query(AnalystProfile).filter(
            AnalystProfile.user_id == analyst_id,
        ).first()

        transactions = self.db.query(CreditTransaction).filter(
            CreditTransaction.user_id == analyst_id,
        ).order_by(CreditTransaction.created_at.desc()).limit(50).all()

        total_earned = sum(t.credits for t in transactions if t.credits > 0)
        total_deducted = sum(t.credits for t in transactions if t.credits < 0)

        return {
            "analyst_id": analyst_id,
            "current_balance": profile.credit_balance if profile else 0,
            "total_earned": total_earned,
            "total_deducted": total_deducted,
            "transaction_count": len(transactions),
            "recent_transactions": [
                {
                    "id": t.id,
                    "action": t.action_type.value if t.action_type else "unknown",
                    "credits": t.credits,
                    "description": t.description,
                    "created_at": t.created_at.isoformat() if t.created_at else None,
                }
                for t in transactions[:10]
            ],
        }

    def get_leaderboard(self, limit: int = 20) -> list[dict]:
        """Get analyst leaderboard ranked by credit balance."""
        profiles = self.db.query(AnalystProfile).filter(
            AnalystProfile.is_active == True,
        ).order_by(AnalystProfile.credit_balance.desc()).limit(limit).all()

        return [
            {
                "rank": idx + 1,
                "analyst_id": p.user_id,
                "credit_balance": p.credit_balance or 0,
                "avg_g2_score": p.avg_g2_score,
                "total_cases_completed": p.total_cases_completed or 0,
                "specializations": p.specializations or [],
            }
            for idx, p in enumerate(profiles)
        ]

    def _create_transaction(
        self,
        analyst_id: str,
        conversation_id: str,
        action_type: CreditActionType,
        credits: int,
        description: str,
        metadata: Optional[dict] = None,
    ) -> dict:
        """Create a credit transaction and update balance."""
        # Get current balance
        profile = self.db.query(AnalystProfile).filter(
            AnalystProfile.user_id == analyst_id,
        ).first()
        current_balance = (profile.credit_balance or 0) if profile else 0
        new_balance = current_balance + credits

        txn = CreditTransaction(
            id=str(uuid.uuid4()),
            user_id=analyst_id,
            conversation_id=conversation_id,
            action_type=action_type,
            credits=credits,
            balance_after=new_balance,
            description=description,
        )
        self.db.add(txn)

        # Update profile balance
        if profile:
            profile.credit_balance = new_balance
        else:
            logger.warning(f"[CREDITS] No profile found for analyst {analyst_id}")

        logger.info(
            f"[CREDITS] {'+' if credits >= 0 else ''}{credits} to analyst {analyst_id}: {description}"
        )

        return {
            "id": txn.id,
            "action_type": action_type.value,
            "credits": credits,
            "description": description,
        }
