"""
Confidence Calibration Module

Scores the confidence of each SAR generation step based on data
completeness, pattern clarity, and model response quality.

Triggers alerts when confidence drops below configurable thresholds:
  - < 0.7: System alert → mandatory senior analyst review
  - < 0.5: Generation paused → manual narrative required

This module is a key differentiator: it makes the AI system
self-aware of its own limitations, preventing low-quality SARs
from reaching filing without human intervention.
"""
from dataclasses import dataclass, field
from typing import Optional
from loguru import logger


@dataclass
class ConfidenceFactors:
    """Individual factors that contribute to overall confidence."""
    data_completeness: float = 1.0       # 0.0-1.0 based on available fields
    pattern_clarity: float = 1.0         # 0.0-1.0 based on pattern match strength
    model_response_quality: float = 1.0  # 0.0-1.0 based on parse success / fallback
    kyc_data_available: bool = True
    transaction_count: int = 0
    alert_count: int = 0
    is_fallback_mode: bool = False
    typologies_matched: int = 0
    conflicting_typologies: int = 0
    missing_fields: list = field(default_factory=list)


@dataclass
class ConfidenceResult:
    """Result of confidence calibration."""
    overall_score: float
    factors: ConfidenceFactors
    risk_level: str          # "GREEN", "AMBER", "RED"
    requires_senior_review: bool
    requires_manual_narrative: bool
    recommendations: list
    breakdown: dict


# Configurable thresholds
THRESHOLD_SENIOR_REVIEW = 0.7
THRESHOLD_MANUAL_REQUIRED = 0.5


class ConfidenceCalibrator:
    """
    Calibrates confidence scores for SAR narrative generation.

    The calibrator evaluates multiple factors and produces a weighted
    confidence score. This score determines whether the narrative
    can proceed to analyst review or requires escalation.
    """

    # Weights for each factor (must sum to 1.0)
    WEIGHTS = {
        "data_completeness": 0.30,
        "pattern_clarity": 0.25,
        "model_response_quality": 0.20,
        "typology_coverage": 0.15,
        "alert_quality": 0.10,
    }

    def calibrate(self, case_data: dict, analysis: dict,
                  typologies: list, generation_method: str) -> ConfidenceResult:
        """
        Run confidence calibration on a generation pipeline result.

        Args:
            case_data: Consolidated case data from step 1
            analysis: Pattern analysis from step 2
            typologies: Matched typologies from step 3
            generation_method: "llm" or "fallback"
        """
        factors = self._compute_factors(
            case_data, analysis, typologies, generation_method
        )

        breakdown = self._compute_breakdown(factors)
        overall = sum(
            self.WEIGHTS[k] * v for k, v in breakdown.items()
        )
        overall = round(max(0.0, min(1.0, overall)), 3)

        risk_level = self._classify_risk(overall)
        requires_senior = overall < THRESHOLD_SENIOR_REVIEW
        requires_manual = overall < THRESHOLD_MANUAL_REQUIRED

        recommendations = self._generate_recommendations(
            factors, overall, breakdown
        )

        result = ConfidenceResult(
            overall_score=overall,
            factors=factors,
            risk_level=risk_level,
            requires_senior_review=requires_senior,
            requires_manual_narrative=requires_manual,
            recommendations=recommendations,
            breakdown=breakdown,
        )

        logger.info(
            f"Confidence calibration: {overall:.3f} ({risk_level}) "
            f"| Senior review: {requires_senior} | Manual: {requires_manual}"
        )

        return result

    def _compute_factors(self, case_data: dict, analysis: dict,
                         typologies: list, generation_method: str) -> ConfidenceFactors:
        """Compute individual confidence factors from pipeline outputs."""
        factors = ConfidenceFactors()

        # --- Data Completeness ---
        customer = case_data.get("customer", {})
        kyc = case_data.get("kyc", {})
        missing = []

        required_customer_fields = ["name", "id", "occupation", "risk_rating"]
        for f in required_customer_fields:
            if not customer.get(f) or customer.get(f) == "N/A":
                missing.append(f"customer.{f}")

        required_kyc_fields = ["source_of_funds", "expected_activity", "kyc_status"]
        for f in required_kyc_fields:
            if not kyc.get(f) or kyc.get(f) == "N/A":
                missing.append(f"kyc.{f}")
                factors.kyc_data_available = False

        total_required = len(required_customer_fields) + len(required_kyc_fields)
        factors.data_completeness = max(0.0, (total_required - len(missing)) / total_required)
        factors.missing_fields = missing

        # --- Transaction Volume ---
        txn_summary = case_data.get("transaction_summary", {})
        factors.transaction_count = txn_summary.get("total_count", 0)
        factors.alert_count = len(case_data.get("alerts", []))

        # --- Pattern Clarity ---
        patterns = analysis.get("patterns_identified", [])
        if not patterns:
            factors.pattern_clarity = 0.3
        else:
            high_conf = sum(1 for p in patterns
                           if p.get("confidence", "MEDIUM") == "HIGH")
            factors.pattern_clarity = min(1.0, 0.5 + (high_conf / max(len(patterns), 1)) * 0.5)

        # --- Typology Coverage ---
        factors.typologies_matched = len(typologies)
        if typologies:
            # Check for conflicting typologies
            typo_names = [t.get("typology_key", "") for t in typologies]
            # Conflicting = e.g., both "structuring" and "trade_based" with equal confidence
            factors.conflicting_typologies = max(0, len(set(typo_names)) - 2)

        # --- Model Response Quality ---
        factors.is_fallback_mode = generation_method == "fallback"
        if factors.is_fallback_mode:
            factors.model_response_quality = 0.5
        else:
            factors.model_response_quality = 0.9

        return factors

    def _compute_breakdown(self, factors: ConfidenceFactors) -> dict:
        """Convert factors into weighted score breakdown."""
        # Typology coverage
        if factors.typologies_matched == 0:
            typo_score = 0.3
        elif factors.conflicting_typologies > 1:
            typo_score = 0.6
        else:
            typo_score = min(1.0, 0.7 + factors.typologies_matched * 0.1)

        # Alert quality
        if factors.alert_count == 0:
            alert_score = 0.2
        else:
            alert_score = min(1.0, 0.5 + factors.alert_count * 0.15)

        return {
            "data_completeness": factors.data_completeness,
            "pattern_clarity": factors.pattern_clarity,
            "model_response_quality": factors.model_response_quality,
            "typology_coverage": typo_score,
            "alert_quality": alert_score,
        }

    def _classify_risk(self, score: float) -> str:
        """Classify overall confidence into risk buckets."""
        if score >= THRESHOLD_SENIOR_REVIEW:
            return "GREEN"
        elif score >= THRESHOLD_MANUAL_REQUIRED:
            return "AMBER"
        else:
            return "RED"

    def _generate_recommendations(self, factors: ConfidenceFactors,
                                  overall: float, breakdown: dict) -> list:
        """Generate actionable recommendations based on confidence gaps."""
        recs = []

        if factors.missing_fields:
            recs.append(
                f"Complete missing data fields: {', '.join(factors.missing_fields)}. "
                f"This would improve data completeness from "
                f"{factors.data_completeness:.0%} to ~100%."
            )

        if factors.pattern_clarity < 0.6:
            recs.append(
                "Low pattern clarity. Consider requesting additional "
                "transaction history or running enhanced due diligence."
            )

        if factors.is_fallback_mode:
            recs.append(
                "Narrative generated using template fallback (LLM unavailable). "
                "Consider regenerating when the LLM service is restored for "
                "higher-quality narrative text."
            )

        if factors.typologies_matched == 0:
            recs.append(
                "No known typologies matched. Analyst should manually assess "
                "whether the activity matches emerging or novel typologies."
            )

        if factors.conflicting_typologies > 1:
            recs.append(
                f"{factors.conflicting_typologies} potentially conflicting typologies "
                f"detected. Senior analyst review recommended to disambiguate."
            )

        if factors.transaction_count < 5:
            recs.append(
                f"Only {factors.transaction_count} transactions analysed. "
                f"Consider expanding the review period for a more comprehensive view."
            )

        if overall < THRESHOLD_MANUAL_REQUIRED:
            recs.append(
                "⚠️ CONFIDENCE BELOW THRESHOLD: This narrative should not be "
                "filed without significant manual review and enhancement."
            )

        if not recs:
            recs.append(
                "Confidence is sufficient. Proceed with standard analyst review."
            )

        return recs
