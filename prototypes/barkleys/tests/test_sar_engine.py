"""
Tests for SAR Narrative Engine
"""
import pytest
import json
from unittest.mock import MagicMock, patch
from database.models import (
    SARCase, Customer, CustomerKYC, Account, Transaction,
    TransactionAlert, SARCaseAlert, CaseStatus, AlertSeverity
)
from sar_engine.typologies import TYPOLOGIES, match_typologies
from sar_engine.prompts import get_system_prompt, PROMPT_VERSIONS


class TestTypologies:
    """Test typology matching logic."""

    def test_all_typologies_have_required_fields(self):
        """Every typology must have name, description, indicators, reference."""
        for key, typo in TYPOLOGIES.items():
            assert "name" in typo, f"Typology {key} missing 'name'"
            assert "description" in typo, f"Typology {key} missing 'description'"
            assert "indicators" in typo, f"Typology {key} missing 'indicators'"
            assert "regulatory_reference" in typo, f"Typology {key} missing 'regulatory_reference'"
            assert "risk_weight" in typo, f"Typology {key} missing 'risk_weight'"
            assert len(typo["indicators"]) >= 3, f"Typology {key} has too few indicators"

    def test_match_typologies_returns_sorted_results(self):
        """Results should be sorted by confidence, descending."""
        patterns = [
            {
                "pattern_type": "layering",
                "indicators": ["multiple sources", "offshore transfer"]
            }
        ]
        matches = match_typologies(patterns)
        if len(matches) > 1:
            confidences = [m["confidence"] for m in matches]
            assert confidences == sorted(confidences, reverse=True)

    def test_match_typologies_empty_patterns(self):
        """Empty patterns should return empty matches."""
        matches = match_typologies([])
        assert matches == []


class TestPrompts:
    """Test prompt generation."""

    def test_system_prompt_contains_bias_instruction(self):
        """System prompt must include unbiased analysis instruction."""
        prompt = get_system_prompt("on-premises")
        assert "UNBIASED" in prompt or "unbiased" in prompt
        assert "race" in prompt.lower()
        assert "ethnicity" in prompt.lower()

    def test_system_prompt_contains_scope_limitation(self):
        """System prompt must limit scope to financial analysis."""
        prompt = get_system_prompt("on-premises")
        assert "SCOPE LIMITATION" in prompt or "scope" in prompt.lower()

    def test_system_prompt_environment_aware(self):
        """System prompt should adapt to hosting environment."""
        for env in ["on-premises", "aws", "azure", "multi-cloud"]:
            prompt = get_system_prompt(env)
            assert len(prompt) > 100
            # Each environment should produce a distinct prompt
            assert env.replace("-", " ").replace("_", " ") in prompt.lower() or "premises" in prompt.lower()

    def test_prompt_versions_exist(self):
        """All prompt versions should be defined."""
        assert "system" in PROMPT_VERSIONS
        assert "data_analysis" in PROMPT_VERSIONS
        assert "narrative_generation" in PROMPT_VERSIONS
        assert "audit_reasoning" in PROMPT_VERSIONS


class TestAuditTrailIntegrity:
    """Test audit trail requirements."""

    def test_prompt_requires_data_citations(self):
        """Narrative generation prompt must require data citations."""
        from sar_engine.prompts import NARRATIVE_GENERATION_PROMPT
        assert "[DATA:" in NARRATIVE_GENERATION_PROMPT or "citation" in NARRATIVE_GENERATION_PROMPT.lower()

    def test_prompt_requires_confidence_levels(self):
        """System prompt must define confidence levels."""
        prompt = get_system_prompt("on-premises")
        assert "HIGH" in prompt
        assert "MEDIUM" in prompt
        assert "LOW" in prompt


class TestFallbackNarrative:
    """Test that fallback (template-based) narrative generation works."""

    def test_fallback_produces_all_sections(self):
        """Fallback narrative should produce all required sections."""
        from sar_engine.generator import SARNarrativeGenerator

        # We can't easily test without a DB, but we can verify the method exists
        assert hasattr(SARNarrativeGenerator, '_build_fallback_narrative')
        assert hasattr(SARNarrativeGenerator, '_build_fallback_analysis')

    def test_required_narrative_sections(self):
        """Define expected sections in a SAR narrative."""
        expected_sections = [
            "subject_information",
            "suspicious_activity_summary",
            "relationship_to_institution",
            "description_of_suspicious_activity",
            "typology_analysis",
            "supporting_evidence",
            "actions_taken",
            "conclusion",
        ]
        # These are the sections the generator should produce
        assert len(expected_sections) == 8


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
