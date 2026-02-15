"""
Profile-Based Assignment Engine

Matches SAR cases to analysts based on:
  - Specialization match (e.g., trade-based ML, cyber fraud)
  - Workload balancing (active case count)
  - Past performance (G2 scores, credit balance)
  - Complexity matching (senior for high-complexity)

Assignment modes:
  1. AUTO   - system picks best analyst
  2. MANUAL - supervisor assigns directly
  3. POOL   - eligible analysts receive notification, first-claim wins
"""
import uuid
from datetime import datetime, timezone
from typing import Optional
from loguru import logger
from sqlalchemy.orm import Session
from sqlalchemy import func

from database.models import (
    AnalystProfile, SARCase, AgentConversation,
    CaseStatus, UserRole, User
)


# ── Specialization taxonomy ──
SPECIALIZATIONS = {
    "trade_based_ml": {
        "keywords": ["trade", "import", "export", "invoice", "shipping", "commodity"],
        "min_role": UserRole.ANALYST,
    },
    "cyber_fraud": {
        "keywords": ["cyber", "phishing", "online", "digital", "crypto", "ransomware"],
        "min_role": UserRole.ANALYST,
    },
    "terrorist_financing": {
        "keywords": ["terror", "financing", "funnel", "hawala", "charity"],
        "min_role": UserRole.SENIOR_ANALYST,
    },
    "structuring_smurfing": {
        "keywords": ["structuring", "smurfing", "split", "threshold", "CTR"],
        "min_role": UserRole.ANALYST,
    },
    "insider_threat": {
        "keywords": ["insider", "employee", "collusion", "override", "access"],
        "min_role": UserRole.SENIOR_ANALYST,
    },
    "sanctions_evasion": {
        "keywords": ["sanction", "embargo", "OFAC", "SDN", "restricted"],
        "min_role": UserRole.SENIOR_ANALYST,
    },
    "shell_company": {
        "keywords": ["shell", "nominee", "beneficial owner", "layering", "offshore"],
        "min_role": UserRole.ANALYST,
    },
    "general_aml": {
        "keywords": ["suspicious", "launder", "unusual", "anomal"],
        "min_role": UserRole.ANALYST,
    },
}


class ProfileAssignmentEngine:
    """Assigns SAR cases to analysts based on profile matching."""

    def __init__(self, db: Session):
        self.db = db

    def assign_case(
        self,
        case_id: str,
        mode: str = "auto",
        manual_analyst_id: Optional[str] = None,
    ) -> dict:
        """
        Assign a case to an analyst.

        Args:
            case_id: The SAR case ID
            mode: 'auto', 'manual', or 'pool'
            manual_analyst_id: Required for manual mode

        Returns:
            Assignment result dict
        """
        case = self.db.query(SARCase).filter(SARCase.id == case_id).first()
        if not case:
            raise ValueError(f"Case {case_id} not found")

        if mode == "manual":
            if not manual_analyst_id:
                raise ValueError("manual_analyst_id required for manual assignment")
            return self._manual_assign(case, manual_analyst_id)
        elif mode == "pool":
            return self._pool_assign(case)
        else:
            return self._auto_assign(case)

    def _auto_assign(self, case: SARCase) -> dict:
        """Auto-assign based on profile matching."""
        complexity = self._estimate_complexity(case)
        required_specs = self._detect_specializations(case)

        # Get eligible analysts
        candidates = self._get_eligible_analysts(required_specs, complexity)

        if not candidates:
            logger.warning(f"[ASSIGNMENT] No eligible analysts for case {case.case_number}")
            return {
                "assigned": False,
                "reason": "no_eligible_analysts",
                "complexity": complexity,
                "required_specializations": required_specs,
            }

        # Score candidates
        scored = []
        for profile in candidates:
            score = self._score_candidate(profile, case, required_specs, complexity)
            scored.append((profile, score))

        scored.sort(key=lambda x: x[1], reverse=True)
        best = scored[0][0]

        # Update case
        case.assigned_analyst_id = best.user_id
        case.assignment_method = "auto"
        case.case_complexity_score = complexity
        case.required_specializations = required_specs
        case.updated_at = datetime.now(timezone.utc)

        # Update analyst workload
        best.active_case_count = (best.active_case_count or 0) + 1
        self.db.commit()

        logger.info(
            f"[ASSIGNMENT] Auto-assigned case {case.case_number} "
            f"to analyst {best.user_id} (score: {scored[0][1]:.2f})"
        )

        return {
            "assigned": True,
            "analyst_id": best.user_id,
            "assignment_method": "auto",
            "match_score": scored[0][1],
            "complexity": complexity,
            "required_specializations": required_specs,
            "runner_ups": [
                {"analyst_id": p.user_id, "score": s}
                for p, s in scored[1:4]
            ],
        }

    def _manual_assign(self, case: SARCase, analyst_id: str) -> dict:
        """Direct supervisor assignment."""
        profile = self.db.query(AnalystProfile).filter(
            AnalystProfile.user_id == analyst_id,
            AnalystProfile.is_active == True,
        ).first()

        if not profile:
            raise ValueError(f"No active analyst profile for user {analyst_id}")

        complexity = self._estimate_complexity(case)
        case.assigned_analyst_id = analyst_id
        case.assignment_method = "manual"
        case.case_complexity_score = complexity
        case.updated_at = datetime.now(timezone.utc)

        profile.active_case_count = (profile.active_case_count or 0) + 1
        self.db.commit()

        return {
            "assigned": True,
            "analyst_id": analyst_id,
            "assignment_method": "manual",
            "complexity": complexity,
        }

    def _pool_assign(self, case: SARCase) -> dict:
        """Return a pool of eligible analysts for claim-based assignment."""
        complexity = self._estimate_complexity(case)
        required_specs = self._detect_specializations(case)
        candidates = self._get_eligible_analysts(required_specs, complexity)

        case.assignment_method = "pool"
        case.case_complexity_score = complexity
        case.required_specializations = required_specs
        case.updated_at = datetime.now(timezone.utc)
        self.db.commit()

        return {
            "assigned": False,
            "assignment_method": "pool",
            "complexity": complexity,
            "required_specializations": required_specs,
            "eligible_analysts": [
                {
                    "analyst_id": p.user_id,
                    "specializations": p.specializations or [],
                    "active_cases": p.active_case_count or 0,
                    "credit_balance": p.credit_balance or 0,
                }
                for p in candidates
            ],
        }

    def _estimate_complexity(self, case: SARCase) -> float:
        """
        Estimate case complexity on a 1-10 scale.

        Factors:
          - Transaction count
          - Number of subjects/entities
          - Risk level from case data
          - Number of typologies matched
        """
        score = 5.0  # baseline
        data = case.case_data or {}
        primary = data.get("primary_subject", {})
        transactions = data.get("transaction_details", [])
        risk = primary.get("risk_score", 50)
        entity_count = len(data.get("associated_entities", []))

        # Transaction complexity
        if len(transactions) > 20:
            score += 1.5
        elif len(transactions) > 10:
            score += 0.8
        elif len(transactions) < 3:
            score -= 0.5

        # Risk driven
        if risk >= 80:
            score += 1.5
        elif risk >= 60:
            score += 0.5
        elif risk < 30:
            score -= 1.0

        # Entity network complexity
        if entity_count > 5:
            score += 1.0
        elif entity_count > 2:
            score += 0.5

        # Cross-border factor
        countries = set()
        for txn in transactions:
            countries.add(txn.get("originator_country", ""))
            countries.add(txn.get("beneficiary_country", ""))
        countries.discard("")
        if len(countries) > 3:
            score += 1.0

        return round(max(1.0, min(10.0, score)), 1)

    def _detect_specializations(self, case: SARCase) -> list[str]:
        """Detect required specializations from case data."""
        case_text = (
            (case.title or "") + " " +
            (case.summary or "") + " " +
            str(case.case_data or "")
        ).lower()

        detected = []
        for spec_name, spec_info in SPECIALIZATIONS.items():
            matches = sum(1 for kw in spec_info["keywords"] if kw.lower() in case_text)
            if matches >= 2:
                detected.append(spec_name)

        if not detected:
            detected = ["general_aml"]

        return detected

    def _get_eligible_analysts(self, required_specs: list[str], complexity: float) -> list:
        """Get eligible analyst profiles."""
        profiles = self.db.query(AnalystProfile).filter(
            AnalystProfile.is_active == True,
        ).all()

        eligible = []
        for profile in profiles:
            # Check max workload
            max_cases = profile.max_active_cases or 10
            if (profile.active_case_count or 0) >= max_cases:
                continue

            # For high complexity, require senior+ role
            if complexity >= 8.0:
                user = self.db.query(User).filter(User.id == profile.user_id).first()
                if user and user.role in (UserRole.ANALYST,):
                    continue

            eligible.append(profile)

        return eligible

    def _score_candidate(
        self,
        profile: AnalystProfile,
        case: SARCase,
        required_specs: list[str],
        complexity: float,
    ) -> float:
        """Score a candidate analyst for case assignment."""
        score = 0.0

        # Specialization match (0-40 points)
        analyst_specs = set(profile.specializations or [])
        if required_specs:
            overlap = len(analyst_specs.intersection(set(required_specs)))
            score += (overlap / len(required_specs)) * 40

        # Workload balance (0-25 points, fewer cases = higher score)
        active = profile.active_case_count or 0
        max_cases = profile.max_active_cases or 10
        load_ratio = active / max_cases
        score += (1 - load_ratio) * 25

        # Performance (0-20 points, based on avg G2 score)
        avg_g2 = profile.avg_g2_score or 5.0
        score += (avg_g2 / 10) * 20

        # Credit balance bonus (0-15 points)
        credits = profile.credit_balance or 0
        score += min(credits / 100, 1.0) * 15

        return round(score, 2)

    def release_case(self, case_id: str, analyst_id: str):
        """Release a case assignment (decrements workload)."""
        profile = self.db.query(AnalystProfile).filter(
            AnalystProfile.user_id == analyst_id,
        ).first()
        if profile and (profile.active_case_count or 0) > 0:
            profile.active_case_count -= 1
            self.db.commit()

    def update_analyst_stats(self, analyst_id: str):
        """
        Recalculate analyst stats from completed conversations.
        Called after G2 grading completes.
        """
        profile = self.db.query(AnalystProfile).filter(
            AnalystProfile.user_id == analyst_id,
        ).first()
        if not profile:
            return

        completed = self.db.query(AgentConversation).filter(
            AgentConversation.initiated_by == analyst_id,
            AgentConversation.g2_score.isnot(None),
        ).all()

        if completed:
            scores = [c.g2_score for c in completed if c.g2_score is not None]
            profile.avg_g2_score = round(sum(scores) / len(scores), 2) if scores else None
            profile.total_cases_completed = len(completed)

        self.db.commit()
